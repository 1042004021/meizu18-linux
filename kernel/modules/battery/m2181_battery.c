// SPDX-License-Identifier: GPL-2.0-only
/*
 * Minimal voltage-based battery driver for Meizu 18 (M2181).
 *
 * The ADSP charger/fuel-gauge service is not enabled in this diagnostic
 * setup.  Capacity is only an uncalibrated voltage-table estimate, not a
 * measured state of charge.  This driver does not control charging and
 * cannot determine charging status or battery health.
 */
#include <linux/module.h>
#include <linux/platform_device.h>
#include <linux/iio/consumer.h>
#include <linux/power_supply.h>
#include <linux/workqueue.h>
#include <linux/of.h>
#include <linux/mutex.h>
#include <linux/devm-helpers.h>

struct m2181_bat {
	struct device *dev;
	struct iio_channel *vbat;
	struct power_supply *psy;
	struct delayed_work poll;
	struct mutex lock;
	int voltage_uv;
	int capacity;
	bool valid;
};

static int volt_to_capacity(int uv)
{
	static const struct {
		int uv;
		int pct;
	} tbl[] = {
		{ 4350000, 100 },
		{ 4300000, 95 },
		{ 4200000, 85 },
		{ 4100000, 75 },
		{ 4000000, 62 },
		{ 3900000, 48 },
		{ 3800000, 34 },
		{ 3700000, 22 },
		{ 3600000, 12 },
		{ 3500000, 6 },
		{ 3400000, 2 },
		{ 3300000, 0 },
	};
	int i;

	if (uv >= tbl[0].uv)
		return 100;
	if (uv <= tbl[ARRAY_SIZE(tbl) - 1].uv)
		return 0;

	for (i = 0; i < ARRAY_SIZE(tbl) - 1; i++) {
		if (uv <= tbl[i].uv && uv >= tbl[i + 1].uv) {
			int d_uv = tbl[i].uv - tbl[i + 1].uv;
			int d_pct = tbl[i].pct - tbl[i + 1].pct;
			int off = tbl[i].uv - uv;

			return tbl[i].pct - (off * d_pct) / d_uv;
		}
	}
	return 0;
}

static int m2181_bat_sample(struct m2181_bat *bat)
{
	int val = 0;
	int ret;

	/* This Qualcomm ADC7 channel reports processed voltage in microvolts. */
	ret = iio_read_channel_processed(bat->vbat, &val);
	if (ret >= 0 && (val < 2000000 || val > 5000000))
		ret = -ERANGE;

	mutex_lock(&bat->lock);
	bat->valid = ret >= 0;
	if (bat->valid) {
		bat->voltage_uv = val;
		bat->capacity = volt_to_capacity(val);
	}
	mutex_unlock(&bat->lock);

	return ret < 0 ? ret : 0;
}

static void m2181_bat_poll(struct work_struct *work)
{
	struct m2181_bat *bat = container_of(work, struct m2181_bat, poll.work);

	m2181_bat_sample(bat);
	power_supply_changed(bat->psy);
	queue_delayed_work(system_freezable_wq, &bat->poll,
			   msecs_to_jiffies(10000));
}

static int m2181_bat_get_property(struct power_supply *psy,
				  enum power_supply_property psp,
				  union power_supply_propval *val)
{
	struct m2181_bat *bat = power_supply_get_drvdata(psy);
	int ret = 0;

	switch (psp) {
	case POWER_SUPPLY_PROP_PRESENT:
		val->intval = 1;
		break;
	case POWER_SUPPLY_PROP_STATUS:
		val->intval = POWER_SUPPLY_STATUS_UNKNOWN;
		break;
	case POWER_SUPPLY_PROP_CAPACITY:
	case POWER_SUPPLY_PROP_VOLTAGE_NOW:
		mutex_lock(&bat->lock);
		if (!bat->valid)
			ret = -ENODATA;
		else if (psp == POWER_SUPPLY_PROP_CAPACITY)
			val->intval = bat->capacity;
		else
			val->intval = bat->voltage_uv;
		mutex_unlock(&bat->lock);
		break;
	case POWER_SUPPLY_PROP_TECHNOLOGY:
		val->intval = POWER_SUPPLY_TECHNOLOGY_LION;
		break;
	case POWER_SUPPLY_PROP_HEALTH:
		val->intval = POWER_SUPPLY_HEALTH_UNKNOWN;
		break;
	case POWER_SUPPLY_PROP_MODEL_NAME:
		val->strval = "M2181";
		break;
	default:
		return -EINVAL;
	}
	return ret;
}

static enum power_supply_property m2181_bat_props[] = {
	POWER_SUPPLY_PROP_PRESENT,
	POWER_SUPPLY_PROP_STATUS,
	POWER_SUPPLY_PROP_CAPACITY,
	POWER_SUPPLY_PROP_VOLTAGE_NOW,
	POWER_SUPPLY_PROP_TECHNOLOGY,
	POWER_SUPPLY_PROP_HEALTH,
	POWER_SUPPLY_PROP_MODEL_NAME,
};

static const struct power_supply_desc m2181_bat_desc = {
	.name = "battery",
	.type = POWER_SUPPLY_TYPE_BATTERY,
	.properties = m2181_bat_props,
	.num_properties = ARRAY_SIZE(m2181_bat_props),
	.get_property = m2181_bat_get_property,
};

static int m2181_bat_probe(struct platform_device *pdev)
{
	struct m2181_bat *bat;
	struct power_supply_config cfg = {};
	int ret;

	bat = devm_kzalloc(&pdev->dev, sizeof(*bat), GFP_KERNEL);
	if (!bat)
		return -ENOMEM;
	bat->dev = &pdev->dev;
	mutex_init(&bat->lock);

	bat->vbat = devm_iio_channel_get(&pdev->dev, "vbat");
	if (IS_ERR(bat->vbat))
		return dev_err_probe(&pdev->dev, PTR_ERR(bat->vbat),
				     "no vbat IIO channel\n");

	ret = m2181_bat_sample(bat);
	if (ret)
		dev_warn(&pdev->dev, "initial battery sample unavailable: %d\n",
			 ret);

	cfg.drv_data = bat;
	bat->psy = devm_power_supply_register(&pdev->dev, &m2181_bat_desc, &cfg);
	if (IS_ERR(bat->psy))
		return dev_err_probe(&pdev->dev, PTR_ERR(bat->psy),
				     "power_supply register failed\n");

	/* Cancel polling before devres unregisters the power supply or IIO. */
	ret = devm_delayed_work_autocancel(&pdev->dev, &bat->poll,
					 m2181_bat_poll);
	if (ret)
		return dev_err_probe(&pdev->dev, ret,
				     "cannot manage battery polling\n");

	queue_delayed_work(system_freezable_wq, &bat->poll,
			   msecs_to_jiffies(1000));
	dev_info(&pdev->dev,
		 "diagnostic voltage-based battery; capacity is estimated\n");
	return 0;
}

static const struct of_device_id m2181_bat_of_match[] = {
	{ .compatible = "meizu,m2181-battery" },
	{ }
};
MODULE_DEVICE_TABLE(of, m2181_bat_of_match);

static struct platform_driver m2181_bat_driver = {
	.probe = m2181_bat_probe,
	.driver = {
		.name = "m2181-battery",
		.of_match_table = m2181_bat_of_match,
	},
};
module_platform_driver(m2181_bat_driver);

MODULE_DESCRIPTION("Meizu M2181 diagnostic battery with estimated capacity");
MODULE_VERSION("0.2");
MODULE_LICENSE("GPL");
