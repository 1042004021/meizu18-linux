// SPDX-License-Identifier: GPL-2.0-only
/*
 * Direct M2181 panel DCS control while the panel is kept in the
 * bootloader-initialized handoff state (allow_power=1, skip_panel_init=Y).
 *
 * The built-in panel driver only forwards brightness when ctx->powered is
 * true, which never happens in handoff mode.  This module finds the same
 * MIPI DSI device and sends the standard DCS commands directly.
 */
#include <linux/device.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/string.h>
#include <drm/drm_mipi_dsi.h>

static struct mipi_dsi_device *m2181_dsi;

static int m2181_panel_set(const char *val, const struct kernel_param *kp)
{
	unsigned int brightness;
	int ret;

	if (!m2181_dsi)
		return -ENODEV;

	if (sysfs_streq(val, "off")) {
		ret = mipi_dsi_dcs_set_display_off(m2181_dsi);
	} else if (sysfs_streq(val, "on")) {
		ret = mipi_dsi_dcs_set_display_on(m2181_dsi);
	} else if (sysfs_streq(val, "sleep")) {
		ret = mipi_dsi_dcs_enter_sleep_mode(m2181_dsi);
	} else if (sysfs_streq(val, "wake")) {
		ret = mipi_dsi_dcs_exit_sleep_mode(m2181_dsi);
	} else {
		ret = kstrtouint(val, 0, &brightness);
		if (ret)
			return ret;
		if (brightness > 4095)
			return -EINVAL;
		ret = mipi_dsi_dcs_set_display_brightness_large(
			m2181_dsi, brightness);
	}

	pr_info("m2181_panel_backlight: command '%s' ret=%d\n", val, ret);
	return ret < 0 ? ret : 0;
}

static const struct kernel_param_ops m2181_panel_ops = {
	.set = m2181_panel_set,
};

module_param_cb(command, &m2181_panel_ops, NULL, 0600);
MODULE_PARM_DESC(command, "DCS command: 0..4095, off, on, sleep or wake");

static int __init m2181_panel_backlight_init(void)
{
	struct device *dev;

	dev = bus_find_device_by_name(&mipi_dsi_bus_type, NULL,
				      "ae94000.dsi.0");
	if (!dev) {
		pr_err("m2181_panel_backlight: DSI device not found\n");
		return -ENODEV;
	}

	m2181_dsi = to_mipi_dsi_device(dev);
	pr_info("m2181_panel_backlight: bound to %s, max brightness 4095\n",
		dev_name(dev));
	return 0;
}

static void __exit m2181_panel_backlight_exit(void)
{
	if (m2181_dsi)
		put_device(&m2181_dsi->dev);
	m2181_dsi = NULL;
}

module_init(m2181_panel_backlight_init);
module_exit(m2181_panel_backlight_exit);

MODULE_DESCRIPTION("M2181 panel direct DCS brightness/display control");
MODULE_LICENSE("GPL");
MODULE_ALIAS("m2181-panel-backlight");
