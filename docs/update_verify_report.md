# FiiO Q11（Savitech SA9312L）固件升级校验机制、SAVfyTag、尾部记录与补丁区分析报告

- 分析对象（只读）：`D:\Desktop\FiiOQ11_FiiO_V0.13.bin`（32,784 字节 = 0x8010，SHA-256 `643663eae29e6d8a648d7fc90b42852cdee954ea7fe450d94e5d3da8358d041d`）
- 新取得的官方材料：`http://fiio-firmware.fiio.net/Q11/FiiO-Q11升级工具.zip`（319,745 字节，SHA-256 `5b5e5fda…f00f6`），内含：
  - `FiiOQ11_FiiO_V0.13.bin`（与本机桌面那份 **逐字节相同**，0 处差异）
  - `Q11固件升级工具.exe`（417,280 字节，SHA-256 `ffdabcf0cc4b19c9867d60c7b5bd2ec82c2c7ddce21d374ad5199291edf33962`；标题串 `SA9312L Write EEPROM (MP) Utility v1.3.0`，也含 `SA902x Write EEPROM (MP) Utility Tool`，PDB 路径 `D:\Code\WriteEeprom(MP)\SA922x\MP_Uty\MPSA9312LWriteEepromUty_20230308_v1p3p0_EE_S\Release\SA902xWriteEepromMPUty.pdb`）
  - `升级说明.docx`（解压→双击工具→选固件→Write EEPROM→提示时重新拔插 Q11→确定→进度条完成→拔下 USB）
- 方法：8051 静态反汇编 + 对官方升级工具 x86 代码做定向反汇编（自写小型 IA-32 解码器，见 `x86dis.py`/`tool_re.py`）+ 对照两个公开的第三方逆向仓库（Fosi MD3 / Fosi DS2，见 §8）+ 数值验证。
- 所有路径中 `file` 指 `.bin` 文件偏移，`EEPROM` = file − 0x10，`CPU`（8051 代码地址）= file − 5（已再次验证：4 个向量目标全部落在 `c0 e0 c0 83 c0 82` 入栈序言上）。

---

## 0. 结论速览

| 问题 | 结论 |
|---|---|
| 16 字节文件头 | `57 54 43 00` = `"WTC\0"` 魔数；`0x4F` = 固定类型字节；`file 0x05–0x0F` 共 11 字节是 **CPU 0x0000–0x000A 的启动补丁代码**（复位 LJMP、INT0 LJMP、一段 5 字节的初始化微脚本），并非版本号/长度/VID/PID。真正描述版本的是 `SAFwLTag`（bcdDevice 0x0013）和 USB 描述符。 |
| 尾部记录 | 文件 `0x8000–0x800F`（EEPROM `0x7FF0–0x7FFF`）= 12 字节校验记录 + 4 字节 0：`c0 92 12 93`(IC 魔数) `00 00` `1a 53 1a 00`(**sum32 = 0x001A531A**) `ed b1`(**CRC-16/XMODEM = 0xB1ED**) `00 00 00 00`。覆盖范围 = `file[0x0000..0x8005]`（含 16 字节文件头与 IC 魔数本身），两项均实测吻合。 |
| 设备端是否校验 | 固件代码**不读** SAVfyTag、不读 `0x4008` 记录、不读顶部尾记录（MOVC/跳转/查表全部枚举过，见 §5）。启动时唯一的自检是芯片 ID：`MOVC CPU 0x2028`(=file 0x202D=0x27) + 0xD9 = 0x00，与 XDATA 0xD0B1 比较（不等则死循环）。 |
| 官方工具是否校验 | **校验**：文件大小必须 0x8010；`sum32`、`CRC-16/XMODEM` 必须等于尾记录；IC 魔数必须 `c0 92 12 93`；头必须 `"WTC\0"+0x4F`；必须含 `SACIdTag` 且其芯片字节 = 0x27。**不校验 SAVfyTag**（工具 exe 里根本没有 `SAVfy`/`WTC`/`c0 92 12 93` 这些字节，解析例程只按立即数逐字节比对标签名）。 |
| SAVfyTag 16 字节 | 穷举 22 种 CRC16、9 种 CRC32、MD5/SHA1/SHA256/SHA512/BLAKE2/SHA3/SHAKE、Adler32、Fletcher16/32/64、FNV、sum/xor 折叠、分块 CRC 等 × 237 个候选区间（含去哈希/置零变体、字节序/取反变体），**全部不匹配**。不是常见校验和；消费者不明（最可能是芯片掩膜 ROM 或厂商内部使用，无法从本文件证实）。 |
| 可写补丁区 | 全零区精确边界：file `0x401C–0x7FFF` = EEPROM `0x400C–0x7FEF` = **CPU 0x4017–0x7FFA，16,356 字节**，CPU 可直接执行（LJMP 可达）。推荐用 **CPU 0x4040–0x7FDF**（file 0x4045–0x7FE4），避开 0x4008–0x401B 处的残留记录与顶部尾记录。 |
| 修改后镜像要能用 | 必须：① 用 `sum32 + CRC16-XMODEM` 重算 file[0x8006..0x800B]（见 `q11_patchkit.py`）；② 不动 file 0x05–0x0F 的启动桩（若动也要重算校验）；③ 不动尾记录魔数/头 `WTC\0`/0x4F/`SACIdTag`；④ 补丁代码只放 0x4017–0x7FFA 且不覆盖非零字节。**未解决项**：掩膜 ROM 是否校验 SAVfyTag（无静态证据；官方工具不校验它是间接反证）。 |

---

## 1. 16 字节文件头逐字段解析（新结论）

```
file 0x00: 57 54 43 00  "WTC\0"  容器魔数（工具解析时逐字节比对）
file 0x04: 4F           固定头字节（工具: cmp [edi+4], 0x4F，不等则 "Error! Fw Error!"）
file 0x05: 02 3D 23     CPU 0x0000: LJMP 0x3D23  → file 0x3D28（复位入口桩）
file 0x08: 02 3A 03     CPU 0x0003: LJMP 0x3A03  → file 0x3A08（INT0 中断服务序言 PUSH ACC/B/DPH/DPL/PSW）
file 0x0B: 01 10 00     CPU 0x0006: 微脚本 "写 1 字节：RAM[0x10] = 0x00"
file 0x0E: 00 00        CPU 0x0009: 脚本结束符 0x00（第二个 0x00 为填充/未用）
file 0x10..             EEPROM 镜像（EEPROM 0x0000 映射到 CPU 0x000B）
```

### 1.1 启动流程（静态跟踪，逐步验证）

1. CPU 0x0000（来自文件头，不在 EEPROM 中）：`02 3D 23` → CPU 0x3D23 = file 0x3D28：
   `78 7F E4 F6 D8 FD 75 81 2F 02 3D 6A`
   = `MOV R0,#0x7F; CLR A; L: MOV @R0,A; DJNZ R0,L; MOV SP,#0x2F; LJMP 0x3D6A`
   → 清内部 RAM 0x01–0x7F，设堆栈指针，跳到 file 0x3D6F。
2. file 0x3D6F：`90 00 06` = `MOV DPTR,#0x0006` → 进入位于 file 0x3D72–0x3DB2 的"微脚本解释器"（`MOVC A,@A+DPTR` 读流；命令按首字节分类：块写 RAM/XDATA、位操作、重复写等；读到 0x00 结束）。
3. 流从 CPU 0x0006（=file 0x000B）开始：`01 10 00 00 00`
   - `01`：块写命令（`ANL A,#0x3F`=1，bit7=0 → `MOV @R0,A` 写内部 RAM）
   - `10`：目标地址 R0=0x10；`00`：数据；R7=1 → 仅写 1 字节；DPTR 走到 CPU 0x0009
   - CPU 0x0009 处 `00` → `JZ 0x3D34` → `02 00 36` = **LJMP 0x0036**（file 0x003B）
4. file 0x003B 起为真正的固件初始化代码（`CLR A; MOV 0x8E,A; MOV 0xE9,#4; MOV P1,#0x7F; …`）。

### 1.2 EEPROM 中断向量表（验证映射偏移 0x0B）

| EEPROM 偏移 | CPU 地址 | 内容 | 目标 |
|---|---|---|---|
| 0x0008 | 0x0013 | `02 3E DE` | LJMP 0x3EDE（file 0x3EE3：PUSH ACC/DPH/DPL… 中断应答写 0xD001） |
| 0x0018 | 0x0023 | `02 12 67` | LJMP 0x1267（file 0x126C：PUSH ACC/B/DPH/DPL/PSW…） |
| 0x0020 | 0x002B | `02 3B 38` | LJMP 0x3B38（file 0x3B3D：PUSH ACC/DPH/DPL/PSW…） |
| 0x0028 | 0x0033 | `02 33 EE` | LJMP 0x33EE（file 0x33F3：PUSH ACC/DPH/DPL/PSW…） |
| 0x002B | 0x0036 | `E4 F5 8E…` | 主程序入口（file 0x003B） |

> 说明：`0x4F` 的含义无法从工具代码进一步判定（工具只做等值比较）；若把 file[0x04..0x0F] 相加恰为 0x101，但这不足以断定它是校验字节，按"固定类型/版本字节"记录并标注**不确定**。

---

## 2. 校验算法：已破解（尾记录 = 累加和 + CRC16/XMODEM）

### 2.1 尾记录（file 0x8000–0x800F / EEPROM 0x7FF0–0x7FFF）

| file | EEPROM | 字节 | 含义 |
|---|---|---|---|
| 0x8000–0x8003 | 0x7FF0–0x7FF3 | `c0 92 12 93` | IC 魔数（工具报错 `Error! File's IC is different from the Tool.`） |
| 0x8004–0x8005 | 0x7FF4–0x7FF5 | `00 00` | 保留（未参与运算） |
| 0x8006–0x8009 | 0x7FF6–0x7FF9 | `1a 53 1a 00` | LE32：`sum(file[0x0000..0x8005]) & 0xFFFFFFFF` = **0x001A531A** |
| 0x800A–0x800B | 0x7FFA–0x7FFB | `ed b1` | LE16：**CRC-16/XMODEM**（poly 0x1021, init 0x0000, 不反射, xorout 0）over `file[0x0000..0x8005]` = **0xB1ED** |
| 0x800C–0x800F | 0x7FFC–0x7FFF | `00 00 00 00` | 填充（工具生成新镜像时写 0） |

数值验证（`q11_patchkit.py` 运行结果）：

```
sum32 = 0x001A531A  crc16(XMODEM) = 0xB1ED
trailer @0x8000: c0 92 12 93 00 00 1a 53 1a 00 ed b1 00 00 00 00
computed fresh : c0 92 12 93 00 00 1a 53 1a 00 ed b1 00000000
refresh_trailer 对原文件是 no-op: True
```

注意覆盖范围 **包含 16 字节文件头**（`"WTC\0"`、0x4F 和 11 字节启动桩都计入）以及 `0x8000..0x8005` 的 IC 魔数与两个 0；**不包含** `0x8006..0x800F` 自身。

### 2.2 官方工具 x86 代码证据（`tool.exe`，ImageBase 0x400000）

| VA | 行为 |
|---|---|
| 0x4045D1–0x4045DA | 累加循环：`movzx edx,[ecx]; dec eax; add ebx,edx; inc ecx`，`eax=0x8006`、`ecx=edi`（文件缓冲首地址）→ **sum32 over file[0..0x8005]** |
| 0x4045DC–0x4045EA | `mov ecx,0x8006; mov edx,edi; xor eax,eax; call 0x405F30` → CRC16，返回值 `ax` |
| 0x4045ED–0x404624 | 把 `buf[0x8006..0x8009]` 与 `ebx`（sum32）逐字节比较；不等 → `0x441898 "Error! Invalid File."` |
| 0x40462A–0x40463F | 把 `buf[0x800A..0x800B]` 与 `ax`（CRC16）比较；不等 → `0x4418B0 "Error! Invalid File.."` |
| 0x404641–0x404663 | `buf[0x8000..0x8003]` 必须为 `C0 92 12 93`；否则 → `0x4418C8 "Error! File's IC is different from the Tool."` |
| 0x40459F–0x4045A7 | `cmp [esp+16], 0x8010` → 不等则 `0x441880 "Error! File size error."` |
| 0x405F30–0x405F5C | CRC 例程：`movzx edi,[edx]; mov esi,eax; shr esi,8; xor esi,edi; shl eax,8; and esi,0xFF; xor ax,[eax*? 表]` → 标准 MSB-first CRC16；表在 VA 0x441100（file 0x40100）头几项为 `0000 1021 2042 3063 4084 50A5 60C6 70E7`，即 **0x1021 多项式、初值 0**（XMODEM）。 |
| 0x404770–0x4049D2 | `ParseFw`：`buf[0..3]=="WTC\0"`、`buf[4]==0x4F`（0x40478A–0x4047BC）；从偏移 1 起扫描标签，逐字节立即数匹配 `S A F w L T a g` 与 `S A C I d T a g`；末尾要求找到 `SACIdTag`（0x4049A8–0x4049C4）且 `buf[SACIdTag+8] == 0x27`（=arg+0x27，arg 为 0）。失败 → `0x4414F0/0x4418F8 "Error! Fw Error!"`。 |
| 0x40517B–0x405213 | "Update File/Save BIN" 生成新镜像时：对 `[ebp+0x18148 .. +0x8006)` 做 sum32（存 `+0x8006..+0x8009` LE）与 CRC16（存 `+0x800A..+0x800B` LE），`+0x800C..+0x800F` 写 0，然后写盘 0x8010 字节（`"wb"`）。**只重算这 6 字节，不重算任何 SAVfyTag**。 |
| 字符串证据 | `Error! File size error.`(0x441880)、`Error! Invalid File.`(0x441898)、`Error! Invalid File..`(0x4418B0)、`Error! File's IC is different from the Tool.`(0x4418C8)、`Error! Fw Error!`(0x4414F0)、`Error! Fw Error!!!`(0x4418F8)、`Write to EEPROM OK!`(0x441700) |
| 不支持/未发现 | 工具内**不存在** `WTC`、`SAVfy`、`c0 92 12 93` 字节常量；`SAVfyTag` 完全不在工具中。`.rdata` (VA 0x454524–) 另有 `SAFwLTag/SAHsDTag/SAFsDTag/SAStrTag` 四个名字字面量（供描述符编辑使用）。 |

**结论**：只要改完镜像后重算 `file[0x8006..0x800B]`（sum32 + CRC16-XMODEM over `file[0..0x8005]`），官方工具就会把修改版当作合法固件接受；`SAVfyTag` 与 `0x4008` 记录不是工具的校验对象。

---

## 3. SAVfyTag 反推结果（未命中）

- 目标值（file 0x294F–0x295E）：`db 52 4f f9 8f 13 c3 86 9f 29 fb 5d 33 9c 62 73`；标签 `SAVfyTag` 在 file 0x2947（CPU 0x2942），值紧随其后；其后是 `10 11 … 1F` 16 字节，然后是两张 255 字节表（CPU 0x296A 起 → file 0x296F，上电复制到 XDATA 0xFC00；CPU 0x2A69 起 → file 0x2A6E，复制到 0xFD00）。
- 穷举脚本 `hash_hunt.py`（默认 5 秒跑完；`--full` 约 72 秒）：
  - **候选区间 237 个**：起点 ∈ {file 0x0000, 0x0004, 0x0005, 0x0006, 0x000B, 0x0010, 0x003B, 0x2005, 0x200C, 0x203B} × 终点 ∈ {0x2005, 0x2947, 0x294F, 0x295F, 0x296F, 0x2B62, 0x3D28, 0x3EE0, 0x3EFA, 0x3F00, 0x3FF8, 0x4008, 0x401C, 0x7FF0, 0x8000, 0x8010}，外加 "去掉 16 字节哈希/置零/只去值" 三种变体，以及标签附近小数据块、只对数据区、只对代码区等。
  - **算法**：MD5、SHA1、SHA256、SHA512、SHA3-256、BLAKE2b-128、BLAKE2s-128、SHAKE128/256 的 `[0:16]/[-16:]/[4:20]`；CRC32（ISO-HDLC、MPEG-2、BZIP2、CKSUM、JAMCRC、POSIX、XFER、CRC32C、CRC32Q，整体与 4 分块）；CRC16 全部 22 种（ARC、MODBUS、USB、MAXIM、IBM-SDLC、CCITT-FALSE、XMODEM、KERMIT、X25、MCRF4XX、GENIBUS、AUG-CCITT、TELEDISK、DNP、DECT-R/X、BUYPASS、DDS-110、T10-DIF、TMS37157、RIELLO、CRC16-A）整体/8 分块/16 分块；Adler32、sum8/16/32（LE/BE）、XOR8、Fletcher16/32/64、FNV1/FNV1a（32/64/分块）、16 路字节加/异或折叠；所有结果再做原序/倒序/16 位交换/32 位交换/64 位交换/按位取反变体，以及 4 字节分块比对。
  - 结果：除"哈希对自身运算"的平凡命中外，**0 命中**（`--full --detailed` 输出与默认一致）。
- 对两条尾记录做同样扫描（`hash_hunt.py --records`）：也命中 0 次（它们不是常见哈希的结果）。
- 因此：**SAVfyTag 的 16 字节不是常见校验/哈希**。可能为：厂商私钥的 MAC/签名截断、加密后的随机令牌、或芯片掩膜 ROM 专用的验证值（"Vfy"=Verify）。**不确定**。
- 但可以确定：① 本固件 8051 代码从不读它（§4）；② 官方 MP 工具不读它、也不在生成新镜像时更新它（§2.2）。工具里存在把 VID/PID/字符串改掉后另存新 BIN 的功能（`SAFwLTag/SAHsDTag/SAFsDTag/SAStrTag` 编辑 + 重算 sum32/CRC16），该流程并不触碰 SAVfyTag——若掩膜 ROM 对 SAVfyTag 做"整镜像内容哈希校验"，官方工具改完描述符保存出的镜像就会无法启动。这是"掩膜 ROM 很可能不校验 SAVfyTag 内容"的**间接反证**（非直接证据）。

---

## 4. 固件端引用审计（任务 2）

脚本 `refs_check.py` 基于 `out/l2.txt`（7,825 条指令，file 0x003B–0x3F09）穷举：

- **MOVC 读取点共 58 处**，DPTR 立即数基址只有这些：`0x2028, 0x2035, 0x2066/67, 0x206B, 0x207D, 0x2246/47, 0x233C, 0x2340, 0x238E, 0x23DC, 0x242A, 0x2478, 0x24C6, 0x26EB, 0x296A, 0x2A69, 0x2B59–2B5C`（后四个都在 255 字节表 1/表 2 范围内）+ 13 处"基址由函数参数/流给出"的间接 MOVC（见下）。
  - 覆盖范围最大只到 CPU `0x296A+254=0x2A68`（表 1，file 0x296F–0x2A6D）和 `0x2A69+254=0x2B67`（表 2 复制循环，file 0x2A6E–0x2B6C；有效数据到 CPU 0x2B5C，CPU 0x2B5D=file 0x2B62 起已是代码），**均不触及 CPU 0x2942/0x294A（SAVfyTag）**。
- **绝对跳转/调用 212 条 LJMP/LCALL + 1 条 AJMP/ACALL**：无一落在 `SAVfyTag(CPU 0x2942–0x2959)`、`0x3FF8 记录(CPU 0x4003–0x4016)`、`顶部尾记录(CPU 0x7FFB–0x800A)`。
- **间接 MOVC 的 13 处**来自三个通用读函数（CPU 0x3E38=读一字节、0x3E51=带偏移读、0x3E7E/0x3E85 其它；见 file 0x3E3D–0x3E82）：`R3=1` MOVX 读 XDATA、`R3=0` 读内部 RAM、`R3=0xFE` 8 位地址 MOVX、其余（0xFF）用 `MOVC A,@A+DPTR` 读代码空间。它们只在代码搬运/邮箱例程（file 0x38BB 起的 `LJMP 0x38BB` 入口，参数为直接地址 0x11=空间、0x12:0x13=地址）里被调用；全部 (space,addr) 组合共 37 组：space=0xFF 时 addr ∈ `0x203E, 0x2050, 0x205A, 0x2064, 0x21F8, 0x2232, 0x2244, 0x2256, 0x233C, 0x2340, 0x238E, 0x23DC, 0x242A, 0x2478, 0x24C6, 0x253C, 0x258C, 0x267D, 0x27EB–0x27F9`（最大读地址 < 0x2820），space=0x00 时 addr ≤ 0xEC。**没有任何一组指向 SAVfyTag 或尾部记录。**
- **0x3D37–0x3DB2 的微脚本解释器**：唯一数据流来源是 `MOV DPTR,#0x0006`（file 0x3D6F 启动桩），只读 CPU 0x0006–0x0009（即文件头内 5 字节），与 SAVfyTag、尾记录无关。固件内部没有任何 `LCALL/LJMP` 指向 0x3D28 或 0x3D37（复位由 CPU 0x0000 的 LJMP 进来），只有 0x0637 一处 `LCALL 0x3DAF`（file 0x3DB4，另一段正常子程序）。
- **启动自检只有芯片 ID**：file 0x00F8–0x010A：`MOV DPTR,#0x2028; MOVC A,@A+DPTR`（= file 0x202D = **0x27**）；`ADD A,#0xD9` → **0x00**；与 `XDATA[0xD0B1]` 比较，不等则 `MOV P3,#0x81; SJMP $` 死循环。之后（0x010C 起）清 0xD0C0–0xD0CC，写 0xD0CD 等外设寄存器，**没有任何整镜像校验**。
- **固件能读到的"代码空间"仅通过 MOVC**（8051 无法 MOVX 写/读代码区），所以不存在另一种隐藏的"读 EEPROM 校验"路径；固件里也没有对 EEPROM 的总线操作代码。

**结论**：设备端 8051 应用固件**不校验 SAVfyTag / 0x4008 记录 / 顶部 16 字节尾记录**。如果存在校验，只可能在未包含在本 `.bin` 中的掩膜 ROM/上电装载逻辑里，无法静态证实。

---

## 5. 对既有报告（`Q11_firmware_analysis_report.md`）的更正

| 原报告说法 | 实际（本次核实） |
|---|---|
| "读代码区 0x2028 处字节（0x49）加 0xD9 得 0x22" | `0x2028` 是 **CPU 地址**，对应 file `0x202D`，字节是 **0x27**（`SACIdTag` 的载荷首字节）；`0x27+0xD9=0x100→0x00`，故期望 `XDATA[0xD0B1]==0x00`，不是 0x22。（0x49 是 file 0x2028 的 ASCII `'I'`，属于误把文件偏移当 CPU 地址。） |
| "0x3FF0–0x400F、0x7FF0–0x7FFF 各有一小段非零数据" | 实际非零位于 **file 0x4008–0x400F**（8 字节）、**0x401A–0x401B**（`02 01`）以及 **file 0x8000–0x800B**（12 字节）；0x3FF0–0x4007、0x4010–0x4019 全 0。 |
| "空闲区 0x4012–0x7FEF 全 0（16,350 字节）" | 精确全零区：**file 0x401C–0x7FFF**（16,356 字节，EEPROM 0x400C–0x7FEF，CPU 0x4017–0x7FFA）。file 0x4010–0x401B 仍有零但夹着记录 `02 01`，不建议用。 |
| "代码区 0x2B5D–0x3EF9" | 第二段代码实际从 **file 0x2B62（CPU 0x2B5D）** 开始；file 0x2B5D–0x2B61 是表 2 尾部字节。表 2 覆盖 CPU 0x2A69–0x2B5C（有效）。 |
| "16 字节校验值……更可能是厂商私有哈希/签名" | 尾记录部分已破解（sum32+CRC16/XMODEM，§2）；SAVfyTag 仍未命中任何常见算法（§3）。此外 16 字节头不是字段而是 0x4F + 11 字节启动代码（§1）。 |

---

## 6. 空闲区精确边界、可执行性与补丁标准模板（任务 4）

### 6.1 镜像非零/全零精确分布

| file 范围 | EEPROM 范围 | CPU 范围 | 长度 | 内容 |
|---|---|---|---|---|
| 0x0000–0x000F | （不在 EEPROM） | 0x0000–0x000A | 16 | `"WTC\0"`+0x4F+启动桩（§1） |
| 0x0010–0x003A | 0x0000–0x002A | 0x000B–0x0035 | 43 | 向量表 4 项 |
| 0x003B–0x2004 | 0x002B–0x1FF4 | 0x0036–0x1FFF | 8,138 | 代码区 1（file 0x2004 为 0x00 结束填充） |
| 0x2005–0x2B6D | 0x1FF5–0x2B5D | 0x2000–0x2B68 | — | 配置/描述符数据区、标签块、表1（0x296F–0x2A6D）、表2（0x2A6E–0x2B61 有效） |
| 0x2B62–0x3EF9 | 0x2B52–0x3EE9 | 0x2B5D–0x3EF4 | 5,016 | 代码区 2（最后一条 `RETI` 在 file 0x3EF9） |
| 0x3EFA–0x4007 | 0x3EEA–0x3FF7 | 0x3EF5–0x4002 | 270 | 全 0（可作极小补丁区，谨慎） |
| **0x4008–0x400F** | **0x3FF8–0x3FFF** | 0x4003–0x400A | 8 | 残留记录 `cd 24 60 00 72 29 78 00`（未解，**勿覆盖**） |
| 0x4010–0x4019 | 0x4000–0x4009 | 0x400B–0x4014 | 10 | 全 0 |
| **0x401A–0x401B** | **0x400A–0x400B** | 0x4015–0x4016 | 2 | `02 01`（未解，**勿覆盖**） |
| **0x401C–0x7FFF** | **0x400C–0x7FEF** | **0x4017–0x7FFA** | **16,356** | **全 0 ← 推荐补丁代码区** |
| 0x8000–0x800B | 0x7FF0–0x7FFB | 0x7FFB–0x8006 | 12 | 尾记录（IC 魔数 + sum32 + CRC16，**勿覆盖**） |
| 0x800C–0x800F | 0x7FFC–0x7FFF | 0x8007–0x800A | 4 | 0 填充（勿动） |

> 注：`0x3FF8` 记录被按 16 位字看成 `0x24CD, 0x0060, 0x2972, 0x0078, 0,0,0,0,0, 0x0102`；其中 `0x0060=HS PID`、`0x2972=VID`、`0x0078=FS PID`，和 `SAFwLTag` 里的值一致，`0x24CD` 不是我们测过的任何 CRC16/sum16，含义**不确定**。固件和工具都不引用它，镜像自带的这 20 字节很可能是厂内烧录/校准残留，保守做法是原样保留。

### 6.2 是否可直接执行

- 8051 代码空间 64 KB，`LJMP` 可达任意 16 位地址；EEPROM 从 CPU 0x000B 连续映射到 0x800A（file 0x10→0x800F），所以 CPU 0x4017–0x7FFA 是合法、连续、可由任意位置 `LJMP`/`LCALL` 进入的代码空间。
- `0x7FFB–0x8006` 也是"可读"的代码空间，但那里是工具校验用的尾记录，且后 4 字节为 0；**不要把代码延伸到 0x7FFA 以后**（"0x7FFF 上限"在本镜像里实际是 file 0x7FFF = CPU 0x7FFA 完结；CPU 0x8007–0x800A 是 0 填充，再往上（EEPROM 之外）无镜像，不应依赖）。
- `0x4017` 前面紧挨 `02 01` 记录，`0x4003` 前面有 8 字节记录；建议留安全边距，使用 **CPU 0x4040–0x7FDF**（file 0x4045–0x7FE4，约 16.2 KB）。

### 6.3 补丁标准模板（8051）

编码规则：`LJMP addr` = `02 hi lo`（file 偏移 = CPU 地址 + 5）；`LCALL addr` = `12 hi lo`。**LJMP 不改变 PSW/ACC/R0–R7/SP**，是唯一推荐的入口钩子。

```
; ① 原代码处（site，CPU 地址 S，file 偏移 S+5）：用 3 字节 LJMP 替换原指令
;    site: 02 <new_hi> <new_lo>      ; 若钩子占用 >3 字节，其余补 00 (NOP)
;    （被覆盖的 n 字节原指令原样搬到新代码开头；n>=3，且这些字节里不能有
;      相对跳转/相对调用 SJMP/JZ/CJNE/DJNZ 等需要重定位的指令——选站时避开）

; ② 新代码（new，CPU 地址 N，位于 0x4017..0x7FFA 的全零区；file 偏移 N+5）
new:
        <被覆盖的 n 字节原指令>          ; 先执行原逻辑（逐字节原样复制）
        PUSH ACC
        PUSH PSW
        PUSH DPL
        PUSH DPH
        ; ---- 你的逻辑：只用 ACC / B / DPTR，不要动 R0–R7 与 PSW 工作寄存器组 ----
        ; （需要用 R0–R7 时先 PUSH 0x00..0x07 —— 仅当当前是 Bank0 才直接对应）
        ; ---- 例：MOV DPTR,#0xD0C9 ; MOV A,#0x1E ; MOVX @DPTR,A ----
        POP DPH
        POP DPL
        POP PSW
        POP ACC
        LJMP S+n                        ; 02 <(S+n)>>8> <(S+n)&0xFF>  回到原流程
```

要点/注意事项：

1. **PSW 必须保存**：`ADD/SUBB/CJNE` 等会影响 C/OV，`PUSH PSW`/`POP PSW` 把 PSW（含进位、工作寄存器组选择位）整体恢复；`PUSH ACC` 保护累加器；用 `MOVX`/`MOVC` 就保护 DPL/DPH。中断永远不要在钩子里擅自开关 `EA`。
2. **被覆盖指令若有相对跳转**（`SJMP rel`、`JZ/JNZ/CJNE/DJNZ/JC/JNC`、`AJMP/ACALL` 同页约束）不可直接搬家：要么把钩子放在不含相对跳转的 3 字节边界，要么把该指令改写成绝对形式（如 `SJMP` → `LJMP`），需要重新手工编码。
3. **钩在函数入口（LCALL 目标）**：`displaced_len` 取到完整的第一条指令（一般 `PUSH` 或 `MOV`），新代码执行完 `body` 后 `LJMP S+n` 继续原函数；不要用 `RET` 代替（原函数的栈帧/调用约定会乱）。
4. **钩在 ISR 内**：照常回跳原流程，由原 `RETI` 收尾；若新增自己的 ISR，必须以 `RETI` 结束并注意 `EA`/优先级。
5. **钩子本身不要改 SP 附近的内存**：启动桩把 SP 设为 0x2F，固件内部另有 RAM 变量区；新增代码如需持久变量，用 XDATA 0xD0xx 的空闲寄存器或保留在 RAM 高端前先确认未被占用。
6. **任何改动（哪怕只改 1 字节数据/字符串）之后必须重算尾记录**：`sum32(file[0..0x8005])` → file 0x8006–0x8009（LE），`CRC16-XMODEM(file[0..0x8005])` → file 0x800A–0x800B（LE）；否则官方工具直接拒收（`Error! Invalid File.` / `Error! Invalid File..`）。
7. **不要动**：file 0x00–0x04（容器头）、file 0x05–0x0F（启动桩，重置入口/INT0/脚本）、file 0x8000–0x8003（IC 魔数）、file 0x4008–0x401B（残留记录）、file 0x2947–0x295E（SAVfyTag，保持原值以规避未知的 ROM 校验）。
8. `q11_patchkit.py` 已实现：`verify()`（复刻工具的全部判定）、`refresh_trailer()`、`add_trampoline(buf, site_cpu, new_cpu, displaced_len, body, save_regs=True)`（自动复制被覆盖字节、包 PUSH/POP、生成回跳 LJMP、写钩子并重算尾记录）。
   实测：以 `site_cpu=0x0036, new_cpu=0x4040, displaced_len=3, body=00` 生成 `demo_hook_test.bin`（SHA-256 `a52ca895…723f`），`verify()` 通过、原 3 字节 `e4 f5 8e`（CLR A; MOV 0x8E,A）在新址完整保留、回跳地址 0x0039 正确。**该 demo 是合成自测物，未在真机验证，不要刷入。**

---

## 7. 官方工具/刷写/恢复调研结果（任务 5）

### 7.1 官方工具与流程

- 工具名：`Q11固件升级工具.exe`（标题 `SA9312L Write EEPROM (MP) Utility v1.3.0`），来自飞傲官方固件包 `http://fiio-firmware.fiio.net/Q11/FiiO-Q11升级工具.zip`（页面：https://fiio.com/newsinfo/835684.html ）。官方升级说明（中文图文）：http://www.fiio.net/newsinfo/835775.html 。
- 流程：Q11 开机通过 USB 接电脑 → 打开工具 → `…` 选 `.bin`（工具立刻校验：文件大小/尾记录/IC/标签，失败会弹 `Error! File size error.` / `Error! Invalid File.` / `Error! File's IC is different from the Tool.` / `Error! Fw Error!`）→ 点 `Write EEPROM` → 弹窗要求重新拔插 USB → 重插后设备进入“烧录模式”（Head-Fi 帖中官方称氛围灯变紫）→ 点确定后进度条走完 → `Write to EEPROM OK!`。
- 工具界面还有 `Read From File` / `Save BIN` / `Read from EEPROM` / `Erase EEPROM` 等按钮（字符串证据），以及修改 VID/PID/bcdDevice/Manufacturer/Product/Serial 的编辑框（保存时自动重算尾记录，见 §2.2）。默认 VID/PID 文本框字符串为 `2972` / `0060`。
- 厂商/生态参考：
  - FiiO 官方 Q11 固件更新公告：https://fiio.com/newsinfo/835684.html （V0.13，2023-04-28 新增 UAC1.0，手机 FiiO Control 切换 UAC1/UAC2）
  - FiiO Q11 FAQ 升级步骤：http://www.fiio.net/newsinfo/835775.html
  - Head-Fi 帖（含官方提供的备用工具 `Q11 burning.zip` 及“烧录模式=紫色灯”的说法）：https://www.head-fi.org/threads/fiio-q11-…-966453/post-17542288
- 第三方对同芯片 HID 厂商通道的逆向（供参考）：
  - https://github.com/BenevolentFutures/fosi-md3/blob/main/docs/savitech.md ：16 字节 HID OUT 报告（SET_REPORT on EP0）：`[seq, 0x12(读选择子；0x11=写), 0xE4(EEPROM op), 0xA0(24Cxx I²C 地址), addr_hi, addr_lo, len(1..16), 0…0]`；设备 32 字节 IN 报告返回数据（offset 6=seq, 7=len, 8..=data）。另有 `f5 ab cd` 的 ISP/模式命令，**不要乱发，可能变砖**。
  - https://github.com/M0Rf30/fosi-ds2-pipewire-config/blob/main/docs/firmware.md ：确认 SA9312 用 32 KiB 外部 I²C EEPROM、8051 内核、`WTC\0` 头、`file_offset − 5` 的代码映射；列出 ddHiFi TC44C、iBasso DC03/DC04 等同类公开固件；指出 2026 年的公开资料里没有 Q11 的恢复/改机成功案例记录。
- 其他参考：HIFIDIY 论坛《魔改的SA9227固件》帖（同门 SA9227 芯片、24C256 TSSOP-8 EEPROM、12 MHz 晶振）：http://bbs.hifidiy.net/thread-1525603-1-1.html ；ddHiFi TC44C 升级说明（同族工具的使用方法，可对照）：https://www.ddhifi.com/en/guide/4467/ 。

### 7.2 砖机恢复

- 软件途径（第一优先）：保留官方 zip 里的原版 `FiiOQ11_FiiO_V0.13.bin`，每次刷改版前先用工具 `Read from EEPROM`/`Read From File` 保存原始数据。HEAD-FI 帖与官方说明都表明设备在**重插后独立进入烧录模式**（并非依赖应用固件的功能），所以只要掩膜 ROM 正常，即使应用固件被改坏，工具重插后仍大概率能重新 `Write EEPROM` 写回原版（**推断，未实测**）。
- 硬件途径（兜底）：拆机用 SOIC-8/TSSOP-8 测试夹 + CH341A（flashrom / ch341eeprom 等）直接在板读出/写回 24C256 级 EEPROM（32 KiB，EEPROM 内容 = 文件去掉前 16 字节头后的 0x8000 字节）。注意：Q11 的 EEPROM 具体丝印型号未在公开资料中找到，按 SA9227/SA9312 同类设计（HIFIDIY 帖：24C256、TSSOP-8）**推断**为 24C256 级 256-Kbit I²C EEPROM。需断电/或按住复位再写。
- 风险提示：芯片若在板 I²C 总线上与主控共享，热夹可能冲突，建议 3.3V 下先尝试软件通道。

---

## 8. “修改后的镜像要能用”条件清单（任务 6）

### 已解决 / 已确认

- [x] 文件结构：0x8010 = 16 字节工具头 + 0x8000 EEPROM 镜像（与官方包内文件逐字节一致）。
- [x] 官方工具的全部文件级校验：大小 0x8010；`sum32`、`CRC-16/XMODEM`（覆盖 file[0..0x8005]）；IC 魔数 `c0 92 12 93`；头 `"WTC\0"`+`0x4F`；`SACIdTag` 芯片字节 0x27。**修改后重算尾记录即可通过工具**（已实现于 `q11_patchkit.py` 并数值验证）。
- [x] 补丁存放区：CPU 0x4017–0x7FFA 全零、连续、可执行；推荐 0x4040–0x7FDF。
- [x] 钩子模板与编码规则、被覆盖指令搬家/寄存器保护/尾记录重算（`add_trampoline` 已生成并通过校验的示例镜像）。
- [x] 设备端 8051 固件自身不校验 SAVfyTag / 尾记录 / 0x4008 记录；启动只查芯片 ID（期望 XDATA[0xD0B1] == 0x00）。
- [x] 官方工具、官方固件来源、同族 HID 协议逆向资料、软件/硬件恢复途径草拟。

### 未解决 / 不确定

- [ ] **掩膜 ROM（不在该 .bin 内）是否校验 SAVfyTag 或整镜像**：无法静态证实。间接反证（官方工具改描述符后不更新 SAVfyTag 仍能出固件）表明大概率不校验，但需真机第一次刷改版验证。
- [ ] SAVfyTag 16 字节的真实算法/用途：常见校验/哈希全部未命中；保持原值不动是最安全的。
- [ ] 0x3FF8–0x3FFB 的 `0x24CD` 及 `02 01` 含义：未知，保持原样、不占用。
- [ ] 工具 `Write EEPROM` 的完整 USB 报文体/分块与“烧录模式”是否完全由掩膜 ROM 提供：本次只逆到校验/更新文件逻辑及部分回读校验，未逐条逆完写路径（可参考 §7 的 HID 协议资料）。
- [ ] 改版固件对 UAC1/UAC2 切换、FiiO Control HID 命令、Windows 驱动匹配（PID/bcdDevice）的影响：未实测，首版补丁应避免改这些。

### 最低风险验证步骤（建议顺序）

1. **备份**：先用官方工具对原机执行 `Read from EEPROM`/保存 BIN（若可用），并与官方 `FiiOQ11_FiiO_V0.13.bin` 比对（应只差/含头及尾记录）；至少保留官方 zip 原包。
2. **回刷原版基线**：用官方工具对原机刷一次未改动的 V0.13 原版，确认“选择→Write EEPROM→重拔插→紫色灯→OK”整条链路在你机器上可用。
3. **零风险改版测试**：用 `q11_patchkit.add_trampoline` 在低风险非关键处（例如只在主循环里插入一条 `MOV A,#0` 之类不影响外设的 `body`，或先选一个只影响无关状态的钩点）生成改版，确认工具接受并刷入，观察是否能正常开机、枚举（VID 2972/PID 0060:0078）、出声、灯色正常。若这一步就失败（设备能进烧录模式但刷后不启动），基本可判定掩膜 ROM 在验 SAVfyTag——立即用官方原版回刷并停止后续修改。
4. **小步单项修改**：从纯数据/字符串（保持长度字段）或与需求直接相关的单个钩子开始，每次只改一个点并记录 file 偏移/CPU 地址；不要动 file 0x00–0x0F、0x2947–0x295E、0x4008–0x401B、0x8000–0x800F。
5. **持续可用**：每次生成后跑 `q11_patchkit.verify(new_buf)` 必须返回空列表，再用官方工具加载（能过“选择文件”一关）再刷。

---

## 9. 本次新增文件（均在 `q11_fw_tools/analysis/`，未改原固件）

| 文件 | 用途 |
|---|---|
| `hash_hunt.py` | SAVfyTag/尾记录 哈希与校验穷举（237 区间 × 多种算法；`--full` 加 CRC 全变体，`--records` 扫尾记录） |
| `refs_check.py` | 8051 引用审计（MOVC 基址、212 条绝对跳转、37 组 0x38BB 读参数）→ 输出 “no firmware reference found…” |
| `x86dis.py` / `tool_re.py` | 小型 x86-32 反汇编器与工具 exe 浏览脚本（`python tool_re.py dis 39d0 3c40`） |
| `q11_patchkit.py` | 文件头/尾记录解析校验、`refresh_trailer()`、`add_trampoline()` 补丁构建器 |
| `demo_hook_test.bin` | `add_trampoline` 合成自测镜像（主入口钩子，未上机，勿刷） |
| `official/Q11_upgrade_tool.zip`、`official/extracted/{firmware.bin,tool.exe,readme.docx}` | 官方升级包及解包件（tool.exe 仅静态读取，未运行） |
| `refs/sa9312_tool.py` | 第三方 SA9312 HID 工具参考脚本（仅存档引用） |
| `update_verify_report.md` | 本报告 |

复现命令：

```bash
cd q11_fw_tools/analysis
python hash_hunt.py --full --detailed      # SAVfyTag 穷举（~72 s）
python hash_hunt.py --records              # 尾记录穷举
python refs_check.py                       # 引用审计
python q11_patchkit.py                     # 验证原文件尾记录/头
python q11_patchkit.py path/to/patched.bin # 验证任意改版
```

### 参考 URL 汇总

- 官方固件包（V0.13 + 升级工具）：http://fiio-firmware.fiio.net/Q11/FiiO-Q11升级工具.zip
- 官方公告：https://fiio.com/newsinfo/835684.html ；官方升级步骤：http://www.fiio.net/newsinfo/835775.html
- Head-Fi Q11 固件帖（备用工具/烧录模式紫灯）：https://www.head-fi.org/threads/fiio-q11-headphone-amplifier-dac-dsd256-384khz-32bit-with-3-5-4-4mm-output-v0-13-firmware-updates-at-2023-04-28-uac-1-0-function-has-been-added.966453/
- Fosi MD3 的 Savitech 记录（HID 读写 EEPROM 协议）：https://github.com/BenevolentFutures/fosi-md3/blob/main/docs/savitech.md
- Fosi DS2 固件/EEPROM 逆向笔记（WTC 头、file−5、同族设备）：https://github.com/M0Rf30/fosi-ds2-pipewire-config/blob/main/docs/firmware.md
- ddHiFi TC44C 升级说明（同族 SA902x 工具用法）：https://www.ddhifi.com/en/guide/4467/
- HIFIDIY 魔改 SA9227 固件帖（24C256 EEPROM）：http://bbs.hifidiy.net/thread-1525603-1-1.html
