// SPDX-License-Identifier: GPL-2.0-only
/*
 * Copyright (C) 2024 Linaro Ltd.
 */

#include <linux/device.h>
#include <linux/delay.h>
#include <linux/mutex.h>
#include <linux/sysfs.h>
#include <linux/mod_devicetable.h>
#include <linux/module.h>
#include <linux/pci-pwrctrl.h>
#include <linux/platform_device.h>
#include <linux/property.h>
#include <linux/pwrseq/consumer.h>
#include <linux/slab.h>
#include <linux/types.h>

struct pci_pwrctrl_pwrseq_data {
	struct pci_pwrctrl ctx;
	struct pwrseq_desc *pwrseq;
	struct mutex r8_lock;
	bool r8_ready_called;
};


/* M2181 r8 diagnostic copy: ready/rescan is never automatic. */
static unsigned int r8_pause_ms = 500;
module_param(r8_pause_ms, uint, 0444);
MODULE_PARM_DESC(r8_pause_ms, "Diagnostic log-flush pause, 0..1000 ms");

static void m2181_r8_trace(struct device *dev, const char *stage, int ret)
{
	dev_info(dev, "M2181_R8 power %s ret=%d\n", stage, ret);
	if (r8_pause_ms)
		msleep(r8_pause_ms);
}

static ssize_t r8_state_show(struct device *dev,
			     struct device_attribute *attr, char *buf)
{
	struct pci_pwrctrl_pwrseq_data *data = dev_get_drvdata(dev);
	ssize_t ret;

	mutex_lock(&data->r8_lock);
	ret = sysfs_emit(buf, "power_on=1 ready_called=%u\n", data->r8_ready_called);
	mutex_unlock(&data->r8_lock);
	return ret;
}
static DEVICE_ATTR_RO(r8_state);

static ssize_t r8_ready_store(struct device *dev,
			      struct device_attribute *attr,
			      const char *buf, size_t count)
{
	struct pci_pwrctrl_pwrseq_data *data = dev_get_drvdata(dev);
	int ret;

	if (!sysfs_streq(buf, "1"))
		return -EINVAL;
	mutex_lock(&data->r8_lock);
	if (data->r8_ready_called) {
		ret = -EALREADY;
		goto out;
	}
	/* Fail closed on an uncertain result: never trigger the native call twice. */
	data->r8_ready_called = true;
	dev_info(dev, "M2181_R8 power ready-parent=%s parent-bus=%s\n",
		 dev->parent ? dev_name(dev->parent) : "none",
		 dev->parent && dev->parent->bus ? dev->parent->bus->name : "none");
	m2181_r8_trace(dev, "ready:before", 0);
	ret = devm_pci_pwrctrl_device_set_ready(dev, &data->ctx);
	m2181_r8_trace(dev, "ready:after", ret);
out:
	mutex_unlock(&data->r8_lock);
	return ret ? ret : count;
}
static DEVICE_ATTR_WO(r8_ready);

static struct attribute *m2181_r8_attrs[] = {
	&dev_attr_r8_state.attr,
	&dev_attr_r8_ready.attr,
	NULL,
};

static const struct attribute_group m2181_r8_group = {
	.attrs = m2181_r8_attrs,
};

struct pci_pwrctrl_pwrseq_pdata {
	const char *target;
	/*
	 * Called before doing anything else to perform device-specific
	 * verification between requesting the power sequencing handle.
	 */
	int (*validate_device)(struct device *dev);
};

static int pci_pwrctrl_pwrseq_qcm_wcn_validate_device(struct device *dev)
{
	/*
	 * Old device trees for some platforms already define wifi nodes for
	 * the WCN family of chips since before power sequencing was added
	 * upstream.
	 *
	 * These nodes don't consume the regulator outputs from the PMU, and
	 * if we allow this driver to bind to one of such "incomplete" nodes,
	 * we'll see a kernel log error about the indefinite probe deferral.
	 *
	 * Check the existence of the regulator supply that exists on all
	 * WCN models before moving forward.
	 */
	if (!device_property_present(dev, "vddaon-supply"))
		return -ENODEV;

	return 0;
}

static const struct pci_pwrctrl_pwrseq_pdata pci_pwrctrl_pwrseq_qcom_wcn_pdata = {
	.target = "wlan",
	.validate_device = pci_pwrctrl_pwrseq_qcm_wcn_validate_device,
};

static void devm_pci_pwrctrl_pwrseq_power_off(void *data)
{
	struct pwrseq_desc *pwrseq = data;

	pwrseq_power_off(pwrseq);
}

static int pci_pwrctrl_pwrseq_probe(struct platform_device *pdev)
{
	const struct pci_pwrctrl_pwrseq_pdata *pdata;
	struct pci_pwrctrl_pwrseq_data *data;
	struct device *dev = &pdev->dev;
	int ret;

	if (r8_pause_ms > 1000)
		return -EINVAL;
	m2181_r8_trace(dev, "probe:enter", 0);
	pdata = device_get_match_data(dev);
	if (!pdata || !pdata->target)
		return -EINVAL;

	if (pdata->validate_device) {
		ret = pdata->validate_device(dev);
		if (ret)
			return ret;
	}

	data = devm_kzalloc(dev, sizeof(*data), GFP_KERNEL);
	if (!data)
		return -ENOMEM;

	mutex_init(&data->r8_lock);
	m2181_r8_trace(dev, "get-sequencer:before", 0);
	data->pwrseq = devm_pwrseq_get(dev, pdata->target);
	m2181_r8_trace(dev, "get-sequencer:after",
			 IS_ERR(data->pwrseq) ? PTR_ERR(data->pwrseq) : 0);
	if (IS_ERR(data->pwrseq))
		return dev_err_probe(dev, PTR_ERR(data->pwrseq),
				     "Failed to get the power sequencer\n");

	m2181_r8_trace(dev, "power-on:before", 0);
	ret = pwrseq_power_on(data->pwrseq);
	m2181_r8_trace(dev, "power-on:after", ret);
	if (ret)
		return dev_err_probe(dev, ret,
				     "Failed to power-on the device\n");

	ret = devm_add_action_or_reset(dev, devm_pci_pwrctrl_pwrseq_power_off,
				       data->pwrseq);
	if (ret)
		return ret;

	pci_pwrctrl_init(&data->ctx, dev);

	dev_set_drvdata(dev, data);
	ret = devm_device_add_group(dev, &m2181_r8_group);
	if (ret)
		return ret;
	m2181_r8_trace(dev, "ready:held-no-rescan", 0);

	return 0;
}

static const struct of_device_id pci_pwrctrl_pwrseq_of_match[] = {
	{
		/* ATH11K in QCA6390 package. */
		.compatible = "pci17cb,1101",
		.data = &pci_pwrctrl_pwrseq_qcom_wcn_pdata,
	},
	{
		/* ATH11K in WCN6855 package. */
		.compatible = "pci17cb,1103",
		.data = &pci_pwrctrl_pwrseq_qcom_wcn_pdata,
	},
	{
		/* ATH12K in WCN7850 package. */
		.compatible = "pci17cb,1107",
		.data = &pci_pwrctrl_pwrseq_qcom_wcn_pdata,
	},
	{ }
};
MODULE_DEVICE_TABLE(of, pci_pwrctrl_pwrseq_of_match);

static struct platform_driver pci_pwrctrl_pwrseq_driver = {
	.driver = {
		.name = "pci-pwrctrl-pwrseq",
		.of_match_table = pci_pwrctrl_pwrseq_of_match,
	},
	.probe = pci_pwrctrl_pwrseq_probe,
};
module_platform_driver(pci_pwrctrl_pwrseq_driver);

MODULE_AUTHOR("Bartosz Golaszewski <bartosz.golaszewski@linaro.org>");
MODULE_DESCRIPTION("Generic PCI Power Control module for power sequenced devices");
MODULE_LICENSE("GPL");
