# 触摸屏接入调研（2026-11-26 夜，未开始实现）

## 原厂事实（来自 captured live FDT）

`i2c@980000`（status ok，400 kHz），子节点：

```
goodix-berlin@5d {
    compatible = "goodix,brl-generic";
    reg = <0x5d>;
    interrupt-parent = <&tlmm>;
    interrupts = <31 0x2008>;      /* IRQ GPIO31 */
    avdd-supply = <&pm8350c_l11>;  /* 0x2e5 */
    iovdd-supply = <&pm8350c_l2>;  /* 0x2de */
    goodix,reset-gpio = <&tlmm 30 0>;
    goodix,irq-gpio   = <&tlmm 31 0x2008>;
    goodix,panel-max-x = <0x5a0>;  /* 1440 */
    goodix,panel-max-y = <0xc80>;  /* 3200 */
    goodix,power-delay-ms = <200>;
    goodix,reset-delay-ms = <100>;
    goodix,reset-active-ms = <10>;
    goodix,irq-on-state = <0>; goodix,reset-on-state = <0>;
}
```

## 主线的三个缺口（都要补）

1. **驱动没有 I²C 版 gt9897**
   - `goodix_berlin_i2c.c` 只匹配 `goodix,gt9916`；
   - `gt9897_data` 只存在于 `goodix_berlin_spi.c`；
   - 内核没有开 `CONFIG_TOUCHSCREEN_GOODIX_BERLIN_I2C`（只有 SPI=m）。
   - 需要：把 `gt9897_data` 移到 core 或复制到 i2c 前端并加入 of_match，
     开启 I2C 配置，编译模块。

2. **PMIC 稳压器节点缺失**
   - 主线的 `pm8350c.dtsi` 只有 temp-alarm/gpio/flash/pwm，
     **没有 LDO 节点（L2/L11）**；
   - 触摸屏的 avdd(3.008 V)/iovdd(1.8 V) 就引用它们。
   - 需要：按 SPMI 地址补 `regulator@` 节点（或先用 fixed-regulator
     占位做 bring-up，之后再规范化）。

3. **i2c0 控制器未启用**
   - 板级 DTS 没有提到 `i2c@980000`；需要 enable 并配好 pinctrl
     （qup_i2c0_default/sleep）、时钟、以及可能的 interconnect。
   - 运行时可用 overlay helper 做（和 UFS/显示同一套办法）。

## 建议实施顺序（下次）

1. 先只启用 i2c0 + 用一个 **fixed-regulator 占位**给 touch 供电，
   加载“改造后的 gt9897 I²C 驱动”，验证 `/dev/input/eventX` 是否出现
   （这一步就能判断 I²C、IRQ、reset 是否通）。
2. 通了以后，再补真正的 pm8350c L2/L11 节点，去掉占位。
3. 最后处理坐标映射（panel-max 1440×3200 → 屏幕 1080×2400）
   与手势/多点上报。

## 风险

- 触摸屏供电当前由 bootloader 打开（借用状态），同显示/UFS 一样；
  做 power-cycle 之后是否还能工作未验证。
- 若 i2c0 的 GENI/互连依赖较多，可能需要先补 `interconnect` 和
  `iommu` 引用，工作量会明显上升。
