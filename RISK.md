# RISK / 风险声明

**中文**

1. 本仓库是第三方非官方修改固件，与飞傲 FiiO、Savitech 无关；未获官方认可或支持。
2. 改版镜像未在真实 FiiO Q11 上验证，仅通过官方工具校验算法的复刻校验与静态/仿真测试。刷写可能导致设备无法启动、无法枚举、功能异常、变砖或损坏，并失去保修；作者不承担任何责任。
3. 刷机前必须自行备份原机固件、保留官方 V0.13 原版并确认可回刷；不会恢复者请勿刷写。
4. 掩膜 ROM 是否校验 `SAVfyTag` 未证实；若改版不启动，请重插 USB 进入烧录模式刷回官方原版，或拆机用 CH341A 编程器写回 24C256 EEPROM。
5. 刷入后氛围灯恒为红色，FiiO Control 的“关闭氛围灯”不再生效。
6. 本补丁不改变音频通路，不实现固定电平 Line Out。Q11 的音量为双联 10 kΩ 模拟电位器，增益为硬件拨杆；固定输出电平只能通过物理端止或拆机旁路电位器实现（拆机失保，风险自负）。
7. 固件镜像版权归原厂/芯片厂商所有，仅限拥有者在自有设备上个人研究/自用；请勿商用或传播牟利。权利人可要求删除。

**English (summary)**

This is an unofficial, third-party firmware modification for FiiO Q11 V0.13. It is not affiliated with or endorsed by FiiO or Savitech. The patched images have NOT been tested on real hardware; only the official flasher's checksum scheme and static/simulation checks were reproduced. Flashing may brick your device or void your warranty — back up your original firmware first and keep the official V0.13 image for recovery. The mask ROM may or may not validate `SAVfyTag` (unknown). After flashing, the ambient LEDs stay red and the FiiO Control "turn off light" option will no longer turn them off. This patch does not alter the audio path and does not implement a fixed-level line out: volume is a dual-gang 10 kΩ analog potentiometer and gain is a hardware switch; fixed-level output requires a physical end-stop or hardware bypass. Firmware images remain the property of their respective rights holders and are provided only for personal study/use by device owners; no commercial use. Use at your own risk.

**V0.14 追加说明**：`Q11_V0.14_LO_RED.bin` / `Q11_V0.14_STOCK_TEST.bin` 仅把 `bcdDevice` 从 0.13 改为 0.14（以及 `SAFwLTag` 两个版本字段）并重算尾记录，用于排查“官方工具点 Write EEPROM 即卡死”是否由同版本号引起；该假设未证实，两版同样**未真机验证**，风险与上文完全相同。
