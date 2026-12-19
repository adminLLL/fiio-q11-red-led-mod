# 飞傲 FiiO Q11 硬件事实调研报告

- 调研日期：2026-12-19
- 调研方式：公开网页检索（官方产品页/参数页/FAQ/快速入门、AudioTOP 拆解、iemsandmusic 评测及 FiiO Control 截图、Head-Fi 官方帖、Battery/音频芯片 datasheet、GitHub 逆向笔记）。**未做实物测量，也未获取官方原理图**；凡属推断均单独标注。
- 本地参考：`q11_fw_tools/photos/` 中已有图片与 AudioTOP 拆解原文（耳机大家坛转载）图片一致，下文以公开 URL 引用。

---

## 0. 结论速览（先纠正此前假设）

| 此前假设 | 调研结论 | 置信度 |
|---|---|---|
| USB 桥是 SA9227/SAVITECH | **不是 SA9227**。Q11 的 USB 音频桥是 SAVITECH **SA9312 系（证据指向 SA9312L）**，屏蔽罩丝印 `SA9312-A2`，裸片丝印 `0512 EFCNJ` | 高（系列）/ 中高（具体后缀） |
| 丝印 0512/EFCNJ 的 QFN 是电池管理或独立 MCU | **它是 USB 音频桥本身**（12.000 MHz 晶振，WLCSP-49，位于屏蔽罩下） | 高 |
| DAC 是 CS43198 ×2 | **单颗 CS43198**（立体声 DAC）；“平衡”由两片 SGM8262-2 接成 BTL 得到，不是双 DAC | 高 |
| 旋钮可能是 ADC 采样后做数字音量 | 官方参数写 “Analog Potentiometer (ADC Sampling)”，但拆解、评测、官方 FAQ 均表明**机械双联电位器直接串在模拟通道**；ADC 采样的用途没有公开证据 | 高（模拟通道）/ 低（ADC 用途） |
| 增益 L/H 可软件调 | 官方只有硬件拨动开关；FiiO Control 截图里**没有增益项** | 中高 |
| 顶部氛围灯可能是单颗 RGB | **顶部 4 颗 LED（RGB）+ 背面 1 颗电源/充电指示灯** | 高（数量）/ 中（单颗封装） |
| 可能存在红色氛围灯 | 官方氛围灯只有**浅蓝 / 黄 / 绿**；“红”仅出现在**关机充电时的电源指示灯** | 高 |
| 可能有 LO / bypass 模式 | **没有**。无 Line Out 模式、无线路输入、无 bypass 电位器；只能靠“L 增益 + 旋钮物理拧到最大” | 高 |

---

## 1. 氛围灯到底是什么

### 1.1 数量、位置
- 顶部开窗内 **4 颗 LED**，电池/电源指示灯 **1 颗**在背面 Type-C 上方，共两套。
  - iemsandmusic 评测原文：“The Q11 has a RGB LED system that is divided into two parts: The part related to the operation of the product **(4 LEDs on the top surface)**, and the part related to the operation of the battery **(1 LED on the back, just above the USB-C input)**.”
    <https://iemsandmusic.com/fiio-q11-review/> [高置信度]
  - AudioTOP 拆解原文：“**数字界面，USB通讯和音频接收**”；“模拟音量电位器…”。[高置信度]
    <http://www.audiotop.net/newsinfo/5566509.html>（转载：<http://erji.net/archiver/?tid-2296134.html>）
  - 飞傲官方快速入门：“⑤RGB氛围灯窗…⑦电源指示灯”。[高置信度]
    <http://fiio-instruction.fiio.net/%E5%BF%AB%E9%80%9F%E5%85%A5%E9%97%A8/2023/Q11.pdf>
  - 第三方评测：“开窗处的**四颗LED**设计…呈现出蓝、黄、绿三种颜色”。[高置信度]
    <https://fiio.com/newsinfo/820812.html>
- 主板上可见 LED 位号 `LED1、LED2、LED3、LED5`（AudioTOP 主板图），未见独立 LED 驱动 IC。是否为 4 颗独立 RGB 封装（每颗 4 脚/6 脚）：官方与拆解只称 “RGB 氛围灯/RGB 灯珠”，照片分辨率不足以确认引脚。[中置信度，单颗 RGB 推断]
  - AudioTOP 主板图：<https://pic4.zhimg.com/80/v2-ac41f18e84f890c588dc4a58552a0673_1440w.webp>

### 1.2 官方颜色/状态定义（原文）
官方 FAQ 第 3 条 “About the Indicator light”：
> “The ambient light window and power indicator in the middle of the Q11 display can each display three colors… Sampling rate supported: PCM ≤48kHz **Light blue**; PCM ＞48kHz **Yellow**; DSD **Green** … Power indicator light: Default **Blue**; Low battery warning **Blue light flashing**; Charging (device off) **Red light is always on, and will be off once the charging is full**; Charging (device on) **Purple light is always on, and once the charging is full, blue light will be always on**.”
<http://www.fiio.cn/newsinfo/818036.html>、<http://jadeaudio.net/Details?article_id=131> [高置信度]

快速入门补充：开机未工作时浅蓝；**氛围灯可在 Android 版 FiiO Control 中关闭**，iOS 不支持控制 Q11（但 Android 设好后会保存到设备）。
- <https://www.fiio.com/newsinfo/818041.html> [高置信度]

### 1.3 是哪颗芯片驱动
- Q11 上没有 SA9227，也没有查到独立灯控 MCU；**唯一的数字控制器是 SA9312 系 USB 桥**（见第 4 节）。拆解列出的主要 IC 只有：CS43198、2×SGM8262-2、电池管理电路、数字界面(SA9312)。[高置信度]
- 由于 Android 版 App 可通过 USB HID 改变“氛围灯开/关（直到重启 / 永久）”、SPDIF、UAC、滤波器，这些状态必然由 USB 桥固件处理并输出到 LED；SA9312L datasheet 提供 `FWIO0/2/4/5/6/7/8`“Firmware assign function I/O”与 I²C 主口。**推断：4 颗氛围灯由 SA9312L 的 FWIO/GPIO（可能经三极管/限流电阻，PWM 调色）直接驱动；具体引脚无公开资料，需实测。** [中置信度]
  - SA9312L datasheet（木瓜科技托管）：<https://www.pawpaw.cn/media/documents/2022-12/SA9312L_V10_201709041.pdf>
- 充电时电源灯变红/紫由充电/电源通路状态决定（关机充电红灯常亮、充满熄灭），与顶部氛围灯窗是两套灯。[高置信度]

### 1.4 红色氛围灯是否可能
- 硬件上，顶部 4 颗既然是 RGB 灯珠，**红色通道物理存在**；原厂固件只是从未把红色用于顶部窗（红色只给关机充电的电源灯）。[中置信度：RGB 封装为推断]
- 官方 App 只提供“Turn on / Turn off (until device restarts) / Turn off (always)”三种，**没有颜色、没有亮度**（见 5.2 截图）。[高置信度]
- 未找到任何官方“红色氛围灯”“自定义颜色”说明；网络搜索亦无玩家成功改色的公开记录。[高置信度（未找到）]

---

## 2. 音量控制架构

### 2.1 官方参数原文
- 飞傲 Q11 参数页 “General specifications”：
  > “Volume control: **Analog Potentiometer (ADC Sampling)**”
  <https://www.fiio.com/q11_parameters>、<http://fiio.cn/q11_parameters> [高置信度]
- 另列：“Knob: Switch/Volume Adjustment”、“Toggle Switch: Gain switch”。[高置信度]

### 2.2 拆解与官方 FAQ 的实证：机械电位器，位于模拟通道
- AudioTOP 拆解原文三处：
  > “此外，就是一根高低增益切换拨杆和**一粒带开关的音量电位器**。从调节手感和输出反馈来判断，它应该是**机械式电位器的直接模拟应用**。”
  > “**模拟音量电位器**，测试中表现优良，任何角度下都有很好的噪声抑制，声道平衡性也做得不错。”
  > “Q11的**音量调节位于模拟通道，并且采用机械电位器**…另一个好处是可以绕过安卓系统的音量调节失真陷阱。”
  <http://www.audiotop.net/newsinfo/5566509.html>、<http://erji.net/archiver/?tid-2296134.html> [高置信度]
- 官方 FAQ 第 13 条（中文对应翡声 FAQ 第 11 节）：
  > “As the potentiometer adjusts the **analog volume**, technically speaking, channel imbalance may occur when adjusting small volumes. So it is suggested to choose low gain, and rotate the potentiometer knob over 9 o'clock.”
  > 中文：“由于**电位器调节的是模拟音量**，技术原理上，电位器旋钮小音量时难免会出现偏音的情况…”
  <https://www.fiio.com/newsinfo/818048.html>、<http://jadeaudio.net/Details?article_id=131> [高置信度]
- 快速入门同样提示小音量偏音、建议低增益并超过 9 点钟。[高置信度]
- 实物照片（AudioTOP，本地同图）：电位器为蓝色本体，顶印 `2246A103`（103 = 10 kΩ，A 型对数曲线；2246 为批次/日期码）；装在独立小板上，焊脚为**两排共 6 个音频脚 + 开关脚**，符合“双联 10 kΩ A 型电位器 + 一体电源开关”的形态；带“哒”声的开/关机即该开关。
  - 电位器：<https://pic3.zhimg.com/80/v2-a730222d3b7c5a6b7e41f6c273cc02f6_1440w.jpg>
  - 安装：<https://pic3.zhimg.com/80/v2-b90e50eec63e5175d78b79307cd5896a_1440w.webp>
  - 本地：`q11_fw_tools/photos/pot.webp`、`img_b.jpg` [高置信度（形态/阻值）；中置信度（对数曲线解读）]

### 2.3 如何理解 “ADC Sampling”
- 同系列 FiiO Q3 参数也写 “模拟电位器（ADC采样）”，而 Q3 官方宣传明确说通过 **ADC 曲线重构** 解决小音量偏音、提升调节精度：<https://www.fiio.com/newsinfo/663022.html>、<https://fiio.com/q3?productfinder>。[高置信度，旁证]
- 但 Q11 的官方 FAQ 仍明确警告“Q11 电位器小音量可能偏音”，说明 Q11 并未用 ADC 重构把偏音消掉；AudioTOP 实测也说它“位于模拟通道”。[中高置信度]
- SA9312L 的引脚表里**没有任何 ADC 引脚**（仅 USB、I²S/DSD、S/PDIF TX、I²C 主口、FWIO0~8 open-drain、12 MHz 晶振）：<https://www.pawpaw.cn/media/documents/2022-12/SA9312L_V10_201709041.pdf>；CS43198 也是纯立体声 DAC（I²C 控制、0.5 dB 步进数字音量、无 ADC）：<https://www.cirrus.com/products/cs43198/>。[高置信度]
- 因此：“ADC 采样”由谁完成、采什么（仅旋钮位置/开关状态？是否另有未曝光的小 ADC？或只是沿用 Q3 的规格文案）**公开资料无法确认**。能确认的是：**音频衰减本身发生在模拟域，旋钮拧到最大时衰减最小，这一点不能由固件改写**。[高（模拟衰减）/ 低（ADC 用途）]
- 另：CS43198 内部确有数字音量寄存器，但 Q11 的旋钮不是通过它控音量（否则不会出现模拟电位器偏音）。[中置信度]

---

## 3. 增益开关 L/H

- 官方快速入门：“增益选择开关：上拨到 H 高增益，下拨到 L 低增益”；参数页：“Toggle Switch: Gain switch”。[高置信度]
- AudioTOP 拆解称其为“手感良好的增益切换开关”，图中是红色本体拨动开关（印有 `0.4VA MAX`），位于输出端一侧，靠近 3.5/4.4 mm 插座与两片 SGM8262-2；**拆解未给出电路走线，也未说明它是否被 MCU 读取**。旁证：Q3 同位置的增益/滤波是多功能按键（灯亮=高增益），可由主控读取；Q11 是纯拨动开关。[中置信度]
  - 拆解图：<https://pic1.zhimg.com/80/v2-4537db11764501d0bca7830f256b9174_1440w.webp>
- FiiO Control 截图（Android 版状态页）只有 SPDIF、UAC、指示灯、低通滤波器四项，**没有增益调节**。[高置信度] <https://iemsandmusic.com/wp-content/uploads/2023/09/screenshot_20230911_223030_fiio-control.jpg>
- 一篇评测（<https://www.fiio.com/newsinfo/821543.html>）称“打开安卓端 FIIO CONTROL APP，可实现对灯光、增益、滤波器的调节”，与官方参数、官方 App 截图矛盾，判为评测夸大/误写。[低置信度]
- 结论：**L/H 是硬件增益切换，无公开的固件/软件层面增益调节**；它是否连接到 SA9312L 的某个 FWIO（使固件能知道当前是 L 还是 H）无公开证据，必须实测。[高（硬件开关）/ 低（可读性）]

---

## 4. 完整音频信号链与芯片

### 4.1 信号链（文字版）
```
USB-C (USB2.0, 数据/充电) 
  → SAVITECH SA9312 系 USB 音频桥（屏蔽罩 SA9312-A2；裸片丝印 0512 EFCNJ；12.000 MHz 晶振；外挂 EEPROM 加载固件）
    → I²S / DSD → Cirrus Logic CS43198 ×1（立体声 DAC，伪差分输出，5 种数字滤波器）
      → SGMICRO SGM8262-2 ×2（每声道一片，4.4 mm 为 BTL 桥接，3.5 mm 单端）
        → 3.5 mm PO（与 S/PDIF TX 共用）
        → 4.4 mm 平衡
```
- DAC：AudioTOP：“DAC: CS43198，Cirrus Logic 的移动级旗舰产品，大颗粒封装。”，“耳放，**每声道一片 SGM8262-2**…能对 32Ω 负载泵出 310mA”。<http://www.audiotop.net/newsinfo/5566509.html> [高置信度]
- 单颗 DAC 如何做平衡：AudioTOP 作者在帖中回复：“43198 是双通道单端输出 DAC，所以耳放接成 BTL，得到平衡输出。”<http://erji.net/archiver/?tid-2296134.html>；Head-Fi 上 FiiO 官方也确认运放为 “SGM8262”：<https://www.head-fi.org/threads/fiio-q11-headphone-amplifier-dac-dsd256-384khz-32bit-with-3-5-4-4mm-output-v0-13-firmware-updates-at-2023-04-28-uac-1-0-function-has-been-added.966453/post-17432312> [高置信度]
- 其他量：CS43198 两颗/单颗争辩在巴哈姆特心得里被提到“单片 CS43198 被部分吧友质疑是否假平衡”：<https://forum.gamer.com.tw/Co.php?bsn=60535&sn=41002>；实际是单 DAC + 双运放 BTL，不是假平衡也不是双 DAC。[高置信度]
- 周边（AudioTOP）：8 粒黄色钽电容（6×100 µF + 2×220 µF）分布去耦；主板另一面为 2600 mAh 软包电池；镁铝合金外壳。另有 8 脚丝印 `4056` 的充电 IC、`1R0` 电感、`R500` 检流电阻，构成电池管理区（与 0512 芯片无关）。[中置信度，4056 为通用锂电线性充电 IC 推断] <https://pic3.zhimg.com/80/v2-7a065b7fc4610d0d89ba73cd692ade32_1440w.webp>、<https://pic1.zhimg.com/80/v2-b02cf83b39f66bee9398768b06504fe8_1440w.webp>
- 3.5 mm 口与 S/PDIF 共用：官方参数 “SPDIF output: 3.5mm port (shared with PO)”；FAQ：“SPDIF output is disabled by default. When using it, please enable the SPDIF output on the FiiO Control app.” <https://www.fiio.com/newsinfo/818049.html>。SPDIF TX 来自 SA9312L 内置 IEC60958 TX（datasheet 特性）。SPDIF 与 PO 的具体模拟开关/耦合走线未公开。[中高置信度]
- 无 3.5 mm 模拟输入：“No, the Q11 does not have line in port and it doesn't support line in mode.” <http://fiio.com.cn/newsinfo/819614.html>；无充电开关：“No, the Q11 does not have a charge switch.” <https://www.fiio.com/newsinfo/819616.html>。[高置信度]

### 4.2 “0512 EFCNJ” 与 “SA9312” 的识别依据
- AudioTOP 拆解在“数字界面，USB通讯和音频接收”这句之前放的图（`v2-b02cf83…`），正是丝印 `0512 EFCNJ` 的芯片 + `12.000` MHz 晶振 + 丝印 `128A` 的 LDO；即 AudioTOP 明确把它归类为 USB 数字界面。[高置信度] <https://pic1.zhimg.com/80/v2-b02cf83b39f66bee9398768b06504fe8_1440w.webp>
- 同一批主板图左侧 U8 位号为金属屏蔽罩，激光刻字 `SA9312-A2`、`221013`，表明屏蔽罩内是 SAVITECH SA9312。芯片丝印 `0512` 与屏蔽罩 `SA9312` 对应同一颗桥芯片（不是独立 MCU，也不是 4056 电池管理）。[高置信度] <https://pic4.zhimg.com/80/v2-ac41f18e84f890c588dc4a58552a0673_1440w.webp>
- AudioTOP 在 KA13 拆解中直接写：“**字符9312的芯片是USB界面SA9312L**”；KA13 是 FiiO 另一款用 SAVITECH SA9312L 的机型（配 CS43131×2 + SGM8262×2）。<https://fiio.com/newsinfo/868880.html> [高置信度]
- 公开逆向笔记 `fosi-md3/docs/savitech.md`：FiiO Q11 **V0.13 升级包内含 “SA9312L Write EEPROM (MP) Utility v1.3.0”**；该工具寻找 Savitech VID `262a`、PID `9312/9300/920e/920f`。并记录同族芯片的 32 KiB I²C EEPROM 以 `WTC` 开头（正是 Q11 固件头）。<https://github.com/BenevolentFutures/fosi-md3/blob/main/docs/savitech.md> [中高置信度：第三方逆向文档，但可与官方包名/固件头交叉验证]
- SA9312L datasheet：49-pin WLCSP（3.53×3.53 mm）、1.8–3.3 V、USB 2.0 HS、UAC 1.0/2.0、DSD64/128/256（Native/DoP）、内置 S/PDIF TX、I²C 主口、HID 中断端点、固定 MCLK 支持 **12 MHz**；“SA9312L need an **EEPROM to load Firmware code** from it”；`FWIO0/2/4/5/6/7/8` 为固件可定义 I/O；**无 ADC 引脚**。<https://www.pawpaw.cn/media/documents/2022-12/SA9312L_V10_201709041.pdf> [高置信度]
- 结论：**Q11 = SAVITECH SA9312L（或同系 SA9312，屏蔽罩 SA9312-A2）+ 12.000 MHz 晶振 + 外部 EEPROM；此前“SA9227”的假设应废弃。** [高置信度：系列/功能；中高：后缀 L]

### 4.3 FCC
- 未找到 FiiO Q11 的 FCC 备案或内部照片。fccid.io 搜索命中的 `Q11` 分别是杭州某公司“Wireless Headset”和深圳某公司“OTT Media Player”，与飞傲无关；FiiO 自身记录是 F30811、F41611、J32011 等带无线功能的产品。Q11 为纯 USB 有线设备，很可能没有 FCC ID，因此**不存在 FCC 内部拆解照可参考**。[中置信度：未找到]
  - <https://fccid.io/2BFQHQ11/Internal-Photos/09-Q11-Internal-Photos-9325028>、<https://fccid.io/2BX2WQ11/Internal-Photos/Internal-Photos-9696986>

---

## 5. Line Out / 固定电平 / bypass 与 FiiO Control 设置项

### 5.1 官方/隐藏 LO 模式
- Q11 参数页、产品页、快速入门、FAQ 均没有 Line Out 模式、固定电平输出模式或“电位器 bypass”；输出口只有 3.5 mm PO/SPDIF 共用与 4.4 mm BAL。官方 FAQ 明确无 line-in / line-in mode。<https://www.fiio.com/q11_parameters>、<http://fiio.com.cn/newsinfo/819614.html> [高置信度（未找到 LO/bypass）]
- 因此“L 增益 + 旋钮拧到最大 = Line Out 固定电平”**不是官方功能**，只是物理上旋钮到顶 + 低增益的模拟状态，电平由硬件决定、不可标定。
- 可参考的官方输出幅度指标（未注明增益档）：3.5 mm “Output amplitude ≥2.4V (no-load)”；4.4 mm “≥4.8V (no-load)”；32 Ω 负载 ≥2.3 V / ≥4.5 V。[高置信度：数值；中：通常对应高增益或最大音量]

### 5.2 FiiO Control（Android）对 Q11 实际开放的设置
来自 iemsandmusic 评测内嵌的 App 实拍截图（页面显示设备 `FiiO Q11`、固件 `V 0.13`、采样率 `384kHz`）：
1. **SPDIF OUT**：`OFF` 开关（默认关，开后在 3.5 mm 口输出 S/PDIF）。
2. **UAC version**：`UAC 1.0` / `UAC 2.0` 单选（V0.13 新增 UAC1.0，用于 Switch/PS5）。
3. **Indicator lights**：`Turn on` / `Turn off (until device restarts)` / `Turn off (always)`。
4. **Lowpass filter**：`Minimum phase fast roll-off filter`、`Fast roll-off, Phase-compensated filter`、`Minimum phase slow roll-off filter`、`Slow roll-off, Phase-compensated filter`、`Non over-sampling filter`。
- 截图中**没有**：增益 L/H、音量滑块、颜色/亮度、LO 模式、均衡器。评测文字：“Unlike the KA5 dongle, the Q11 has far fewer features to be modified by the application.”
  - 状态页：<https://iemsandmusic.com/wp-content/uploads/2023/09/screenshot_20230911_223030_fiio-control.jpg>
  - 滤波器页：<https://iemsandmusic.com/wp-content/uploads/2023/09/screenshot_20230911_223057_fiio-control.jpg>
  - 指南页：<https://iemsandmusic.com/wp-content/uploads/2023/09/screenshot_20230911_223133_fiio-control.jpg>
  - 评测正文：<https://iemsandmusic.com/fiio-q11-review/> [高置信度]
- 官方口径一致：产品页 “The Q11 can be controlled by the FiiO Control app, with settings of ambient light on/off, filter selections, etc.”、UAC1.0/2.0 “switch in the FiiO Control APP”；FAQ：iOS 版 App 不能控制 Q11，Android 设置后保存到设备。<http://fiio.cn/q11>、<https://www.fiio.com/newsinfo/818041.html> [高置信度]
- 飞傲产品页另称 “Q11 supports UAC1.0 and UAC2.0 modes*”；Q11 FAQ 第 19 条即 V0.13 升级教程。<http://fiio.cn/q11>、<https://www.fiio.com/newsinfo/835775.html> [高置信度]

---

## 6. 固件版本、升级工具、文件格式与社区资料

### 6.1 官方固件
- 公开可查到的最新（也是检索到的唯一）版本：**V0.13，2023-04-28**，更改点：**新增 UAC1.0 模式**（可接 Switch/PS5）；UAC1.0 与 2.0 需在手机 FiiO Control 切换。
  - 中文发布：<https://fiio.com/newsinfo/835684.html>
  - 英文发布：<https://www.fiio.com/newsinfo/835776.html>
  - 标题佐证：Head-Fi 官方帖 “V0.13 firmware updates at 2023-04-28: UAC 1.0 function has been added.” <https://www.head-fi.org/threads/fiio-q11-headphone-amplifier-dac-dsd256-384khz-32bit-with-3-5-4-4mm-output-v0-13-firmware-updates-at-2023-04-28-uac-1-0-function-has-been-added.966453>
  - 从发布页 HTML 中提取到的实际包地址：`http://fiio-firmware.fiio.net/Q11/FiiO-Q11升级工具.zip`（页面显示为“Q11固件下载链接：点击”）。[中高置信度：链接来自官方页源码，文件名含“升级工具”]
- **V0.12 或更早版本**：未找到任何官方页面、论坛汇总或镜像。[高置信度（未找到）] 官方固件汇总入口：<https://forum.fiio.com/firmwareDown.do>

### 6.2 升级工具与流程
- 官方 FAQ 第 19 条（工具名：**Q11 Firmware update tool**）：
  1. Q11 开机，USB 连 Windows 电脑；2. 双击运行 “Q11 Firmware update tool”；3. 点 `…` 选择固件文件并打开；4. 点 **`Write EEPROM`**；5. 弹出提示后重新插拔 Q11 再点 OK；6. 进度条完成后出现 `Write to EEPROM OK!`，点 OK 退出。
  <https://www.fiio.com/newsinfo/835775.html>、<http://www.fiio.net/newsinfo/835775.html> [高置信度]
- 公开逆向文档指出该工具内部名称是 **“SA9312L Write EEPROM (MP) Utility v1.3.0”**，匹配 Savitech VID `262a`、PID `9312/9300/920e/920f`。<https://github.com/BenevolentFutures/fosi-md3/blob/main/docs/savitech.md> [中高置信度]
- Head-Fi 帖中 FiiO 客服曾建议“先开工具选固件、再插 Q11 开机、点 Write EEPROM”，并称“进入 burning mode 后氛围灯显示紫色”（原文误写成 Q7），但该用户反馈灯始终是蓝色、工具卡死/报 “EEPROM can't be written”；FiiO 后续给了另一版工具。**“烧录模式紫色灯”只能算未证实线索，且可能实际指电源灯/充电紫灯。** [低置信度] <https://www.head-fi.org/threads/fiio-q11-headphone-amplifier-dac-dsd256-384khz-32bit-with-3-5-4-4mm-output-v0-13-firmware-updates-at-2023-04-28-uac-1-0-function-has-been-added.966453/post-17542288>
- 未找到 Q11 的官方“变砖恢复/强制下载模式”文档；官方升级说明只覆盖正常 `Write EEPROM` 流程。[高置信度（未找到）]

### 6.3 固件文件格式
- 第三方逆向笔记：SA9312L 固件位于 **32 KiB I²C EEPROM（24Cxx 类）**，容量 32 KiB（地址 0x8000 回绕到 0），镜像以 `WTC` 开头，内含 `SAFwLTag`、`SACIdTag`、`SAHIDTag`、`SAVITECH` 结构；更新即整片写 EEPROM。读取命令（HID 16 字节报告：`seq 12 e4 a0 addr_hi addr_lo len …`）是从 Q11 升级工具中还原的；同文档警告未知 HID 命令可能让桥芯片进入 update/ISP 模式导致变砖。<https://github.com/BenevolentFutures/fosi-md3/blob/main/docs/savitech.md> [中高置信度]
- 本机现有 V0.13 镜像为 32784 字节（0x10 文件头 + 0x8000 负载，`WTC\0` 魔数），与此吻合。[本地观察，高置信度]
- 同类芯片说明（Fosi DS2 的 SA9312 系笔记）：程序是 Keil-C51 8051 镜像装在 EEPROM 中，`WTC\0` 头；软件读取在部分设备上不可行，硬件用 SOIC-8 夹子 + CH341A 读 24Cxx 更稳妥。<https://github.com/M0Rf30/fosi-ds2-pipewire-config/blob/main/docs/firmware.md> [中置信度，旁证]

### 6.4 玩家逆向 / MOD 资料
- 未找到任何专门针对 Q11 的固件 MOD、自定义固件、刷机工具或 GitHub 项目。[高置信度（未找到）]
- 唯一相关公开资料是上述 `BenevolentFutures/fosi-md3` 的 `docs/savitech.md`/`docs/history.md`：作者为逆向另一款 Savitech 桥设备，**借用了 FiiO Q11 的升级工具**还原 EEPROM 读命令，并明确提醒“Q11 固件负载不是 MD3 镜像，绝不可写到 MD3”。<https://github.com/BenevolentFutures/fosi-md3/blob/main/docs/history.md> [中高置信度]
- 其余中文论坛（耳机大家坛、Head-Fi、巴哈姆特、什么值得买）只有开箱、评测、拆解与升级求助，无改灯/改增益/改 LO 的公开案例。[高置信度（未找到）]

---

## 7. 同类飞傲产品旁证（注明“旁证”）

| 型号 | 灯/显示 | 音量架构 | 对 Q11 的旁证意义 | 来源 |
|---|---|---|---|---|
| **Q3**（2021） | 旋钮上 RGB 采样率灯：≤48k 蓝、>48k 黄、DSD 绿；充电/开机另有灯色 | 官方参数 “Volume Scroll Potentiometer + ADC Sampling”；官方称“模拟电位器 + **ADC 曲线重构**”消除小音量偏音 | **旁证**：FiiO 的 “ADC Sampling” 在支持该功能的机型上用于读取电位器位置并重构音量曲线；Q11 规格同样写 ADC Sampling，但 FAQ 仍称模拟电位器会偏音，说明不能把 Q3 的行为直接套到 Q11 | <https://www.fiio.com/q3?productfinder>、<https://www.fiio.com/newsinfo/663022.html>、<http://fiio.net/q3mqab_parameters> |
| **Q15**（2023） | 1.3" TFT 屏，采样率颜色：青/黄/绿/紫等；有 PO/LO 共用 3.5 mm | “Encoder knob”（编码器），非机械模拟电位器；多档增益、软件菜单 | **旁证**：更高端机型才用屏幕+编码器+LO；Q11 无屏、无 LO，不能假设 Q11 有隐藏的软件 LO/增益菜单 | <https://www.fiio.com/q15_parameters>、<https://fiio.com/newsinfo/883977.html> |
| **KA13**（2023 小尾巴） | 无氛围灯 | 无电位器；按键 + FiiO Control（软件） | **旁证**：KA13 拆解明确“字符 9312 的芯片是 USB 界面 SA9312L”，与 Q11 屏蔽罩 SA9312-A2、升级包 SA9312L 工具相互印证 Q11 的桥芯片身份 | <https://fiio.com/newsinfo/868880.html> |
| **KA11**（2023） | 无氛围灯 | 无电位器；固件说明称 FiiO Control 的音量是对前端音量的“补充” | **旁证**：FiiO App 的“音量”在无模拟电位器的机型上是主机音量补充；Q11 App 里根本没有音量滑块，因为音量在模拟域 | <https://forum.fiio.com/note/showNoteContent.do?id=202403061706174125325>、<https://www.fiio.com.tw/pages/ka11-download> |

---

## 8. 对固件修改方案的启示

1. **“L 增益 + 旋钮最大 = 固定 Line Out 电平”无法由固件保证，只能算物理状态。** 旋钮是双联 10 kΩ 模拟电位器直接衰减，增益是硬件拨动开关，官方没有 LO/固定电平/bypass 模式；固件既不能把电位器“设到最大”，也不能把 L 档输出校准为某个 Line Out 电平。若必须得到稳定、可复现的 Line Out 电平，需要改硬件（固定分压/旁路电位器），而不是改固件。[高置信度]
2. **“氛围灯固定红色”在灯珠层面可行，难点在触发条件。** 顶部 4 颗是 RGB 灯，原厂固件通过 SA9312L 控制它们；把颜色改成红色理论上只需改固件的 RGB 输出表/状态机。但要把红色与“L 增益 + 旋钮最大”绑定，固件必须能读到这两个状态：
   - SA9312L datasheet 没有 ADC 引脚，只有 open-drain 的 FWIO 与 I²C 主口；
   - 增益开关是否接到某个 FWIO、电位器是否有 ADC（或经 I²C 器件）回传到 SA9312L，**公开资料均无证据**。
   建议先做硬件飞线/逻辑分析仪实测：拨动 L/H、旋转电位器时，观察 SA9312L 的 FWIO 电平、I²C 总线（EEPROM 之外是否还有从设备）以及是否有 PWM/ADC 相关变化。若两者都读不到，则纯固件无法实现该条件，只能改为可读取的替代触发源（例如某一音频格式/状态、或由 HID 命令主动触发红灯），或增加硬件检测。[中置信度（灯可控）/ 高置信度（可读性未知）]
3. **可以先验证“红色是否被原厂固件支持”。** 官方从未在顶部窗用过红色；但 SA9312L 的 FWIO 驱动 RGB 时红通道是物理存在的。若逆向/试改 RGB 表出现红色，说明驱动层没有封死红色；若出现的是错误颜色（如紫色只出现在充电状态），需区分是顶部 4 颗灯还是电源灯的状态。Head-Fi 提到的“烧录模式氛围灯紫色”未证实，不可作为依赖。[中置信度]
4. **固件镜像与升级路径风险高。** V0.13 是 32 KiB 外部 EEPROM 镜像（`WTC` 头），官方工具是 “SA9312L Write EEPROM (MP) Utility”；公开资料只确认了 EEPROM **读**命令，未知 HID 命令可能进入 ISP/变砖，且 Q11 无公开恢复模式。**在改任何字节前应先硬件读出并保存整片 EEPROM 两份并校验，确保可用 24Cxx 编程器（SOIC-8 夹子/飞线）回写**；不要把 Q11 镜像写到其他 Savitech 设备，也不要依赖官方工具作为唯一回滚手段。[中高置信度]
5. **官方 App 通道可作为调试抓手但不等于固件接口。** App 能改的只有 SPDIF、UAC 版本、指示灯模式、滤波器；说明 SA9312L 固件里已有处理 HID 设置、驱动 LED、切换 S/PDIF/UAC/滤波的代码路径。若要在固件里加“红色 + 条件”，可先定位这些状态机与 LED 驱动函数；但“增益/旋钮”读数不在现有 App 能力内。[中置信度]
6. **不要再找 V0.12 或所谓隐藏 LO 固件。** 公开渠道只有 V0.13，未发现旧版下载或带 LO 的固件；不同版本固件不会改变硬件没有 LO 模式这一事实。[高置信度]

---

## 9. 未找到 / 存疑清单

- 未找到：FiiO Q11 的 FCC 内部照片/备案（无 FCC ID 证据）。
- 未找到：Q11 官方原理图、PCB 走线、电位器/增益开关到 SA9312L 的具体连线。
- 未找到：Q11 “ADC Sampling” 由哪颗器件执行、采样值用途。
- 未找到：V0.12 或更早固件、任何 Q11 专属 MOD/自定义固件/刷机项目。
- 未找到：顶部氛围灯红色或自定义颜色的官方/玩家记录。
- 存疑：顶部 4 颗是否每颗均为 RGB 封装（拆解照片分辨率不足）。
- 存疑：Head-Fi 客服“burning mode 氛围灯紫色”的说法（原文误写 Q7，且用户未复现）。
- 存疑：增益开关是否可被固件读取；评测称 App 可调增益与官方 App 截图矛盾，判为误写。

---

## 10. 主要来源索引

1. 飞傲 Q11 参数页：<https://www.fiio.com/q11_parameters>、<http://fiio.cn/q11_parameters>
2. 飞傲 Q11 产品页：<http://fiio.cn/q11>
3. 飞傲 Q11 FAQ 列表：<https://fiio.com/q11_faq>；指示灯说明：<http://www.fiio.cn/newsinfo/818036.html>；SPDIF：<https://www.fiio.com/newsinfo/818049.html>；偏音：<https://www.fiio.com/newsinfo/818048.html>；线路输入：<http://fiio.com.cn/newsinfo/819614.html>；充电开关：<https://www.fiio.com/newsinfo/819616.html>；App 控制：<https://www.fiio.com/newsinfo/818041.html>
4. 飞傲 Q11 快速入门（中/英）：<http://fiio-instruction.fiio.net/%E5%BF%AB%E9%80%9F%E5%85%A5%E9%97%A8/2023/Q11.pdf>
5. AudioTOP 拆解：<http://www.audiotop.net/newsinfo/5566509.html>；论坛全文转载（含全部图片链接与作者回帖）：<http://erji.net/archiver/?tid-2296134.html>
6. iemsandmusic Q11 评测（含 FiiO Control 截图）：<https://iemsandmusic.com/fiio-q11-review/>
7. 固件 V0.13：<https://fiio.com/newsinfo/835684.html>、<https://www.fiio.com/newsinfo/835776.html>；升级说明：<https://www.fiio.com/newsinfo/835775.html>
8. Head-Fi 官方帖：<https://www.head-fi.org/threads/fiio-q11-headphone-amplifier-dac-dsd256-384khz-32bit-with-3-5-4-4mm-output-v0-13-firmware-updates-at-2023-04-28-uac-1-0-function-has-been-added.966453>
9. SA9312L datasheet：<https://www.pawpaw.cn/media/documents/2022-12/SA9312L_V10_201709041.pdf>；SA9312L 产品页：<https://www.pawpaw.cn/zh-hans/products/model/SA9312L>
10. CS43198 产品页：<https://www.cirrus.com/products/cs43198/>
11. fosi-md3 Savitech 逆向笔记：<https://github.com/BenevolentFutures/fosi-md3/blob/main/docs/savitech.md>、<https://github.com/BenevolentFutures/fosi-md3/blob/main/docs/history.md>
12. Fosi DS2（SA9312 系）固件逆向笔记：<https://github.com/M0Rf30/fosi-ds2-pipewire-config/blob/main/docs/firmware.md>
13. 旁证：Q3 <https://www.fiio.com/q3?productfinder>、<https://www.fiio.com/newsinfo/663022.html>；Q15 <https://www.fiio.com/q15_parameters>；KA13 拆解 <https://fiio.com/newsinfo/868880.html>；KA11 固件说明 <https://forum.fiio.com/note/showNoteContent.do?id=202403061706174125325>
