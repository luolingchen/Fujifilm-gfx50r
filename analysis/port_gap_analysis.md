# 移植缺口核查：0x6100 消费者 / 50R 侧框架

对象：`FWUP0014.DAT`（XE3 v1.32 主固件，107,104,384 B）、`GXUP0002.DAT`（GFX 50R 固件，53,544,208 B）、
`gfx50r-tetss1.zip`（50R mod：ffboot.bin 191,420 B + ffsys.bin 2048 B）。
约定：两个 `.DAT` 全文 XOR 0xFF 后才是明文（`inv`）。

## 0. 结论

1. **0x6100 的接收端仍无法在现有镜像里证实**：`FM_XPP` 调 `0xD04888`（以及另一处 `0x162BDAC`）
   落到 XE3 主固件段里的都不是函数入口，而是函数体中间，说明 `FM_XPP` 绑定的 app 构建与
   `FWUP0014.DAT` 不完全一致。但 `0x6100` 的**协议形态**已经确认（请求标签 + 16 槽应答表）。
2. **GFX 50R 没有 FM 框架**：`GXUP0002.DAT` 全盘无 `FMBPATCH/FMDU/FMBR/OUTC/FM_XPP`，
   50R 的 mod 包 ffboot 也是另一套东西（`G50RF08` / `A:\BOOT.LOG` / GVFF 浮点表），
   所以"把 `FM_XPP.BIN` 搬到 50R"这条路不成立，50R 侧只能走原生补丁。
3. 50R 的 Color Chrome Effect 只以 UTF-16 界面资源形式存在（文件 0x1B3AEB4 起 34 处），
   落在 8 条段表项**覆盖不到**的资源区，8 个已解码段里没有任何 `CHROME` 宽字符串锚点，
   因此 50R 的 CC 实现本体尚未定位。

---

## 1. 新工具：XE3 主固件段表与 method4 解码

XE3 `FWUP0014.DAT`（`inv` 后）段表在 file `0x1202C0`，`0x24` 字节/项，9 个 u32，字段顺序（观测）：

```
[?, ?, ?, id, load, size, ?, ?, dat_off]      （e5..e7 的第二个字段为 0x20，含义未定）
```

是否压缩以 `dat_off` 处的段头为准：s5/s6 的 `dat_off` 处是 method4 头。前 8 条（id 1..8）：

| id | load | size | dat_off | 说明 |
|----|------|------|---------|------|
| 1 | 0x1E0000 | 0x3F89D0 | 0x1270000 | 未压缩 |
| 2 | 0x6F0000 | 0x90330 | 0x1830000 | 未压缩 |
| 3 | 0x950400 | 0x39BC0 | 0x130000 | 未压缩 |
| 4 | 0xA50400 | 0x39BC0 | 0x1B0000 | 未压缩 |
| 5 | 0xB51000 | 0x4A1000 | 0x230000 | **method4**，头在 file 0x230268 |
| 6 | 0x1417000 | 0x6E8000 | 0x470000 | **method4**，头在 file 0x470268 |
| 7 | 0 | 0x6E8000 | 0x850000 | 视图项 |
| 8 | 0 | 0 | 0x1110000 | |

section-5 的 method4 头：`unpacked=0x4A06EC, packed=0x238EEB, pages=0x8F, page=0x4000, method=4`；
解码结果 `xe3_s5.bin` 4,851,436 B，基址 `0xB51000`。section-6：`unpacked=0x6E8000`，基址 `0x1417000`。

工具（`xfer/`，已同步到 `scripts/`）：
`m4.py`（method4 解码，`python m4.py <DAT> <dat_off> <out>`）、
`disx.py`（在 `xe3_s5.bin` 上按 VA 反汇编）、
`apprefs.py`（枚举 `FM_XPP` 里指向 app 段的字面量并验证落点是什么）。

**映射自校验**：`FM_XPP` 中指向 app 的字面量按 `+0xB51000`/`+0x1417000` 映射后，
多数落在可解码的指令序列上（如 0xD03A90..0xD03AE4 连续七条指令、0xCEC038 的 `push`），
说明段基址与 `FM_XPP` 的运行时基址 `+0x02ED87E8` 都是对的。

## 2. 0xD04888 对不上（证据）

`FM_XPP` 里两处 0x6100 请求发送点（`file 0x1BCBC` 函数）用字面量 `0x00D04888` 作为 `blx r3` 的目标：

- 0xD04888 在 section-5 offset `0x1B3888`，解出来是 `E5963000` = `ldr r3,[r6]`，
  处在函数 `0xD04840` 的循环体内（`push {r3,r4,r5,r6,fp,lr}` 在 0xD04840，
  循环体 0xD04870..0xD04890 用 `r4`/`r5`/`r6`），**不是入口**。
- 另一处外部调用目标 `0x162BDAC`（section-6，offset 0x214DAC）同样是函数体中段
  （前一条是 `movw r3,#0xd53c`，后随 `movt`、`str`、`pop {fp,pc}`），也不是入口。
- 两个目标都落在指令边界上、上下文都是完整可解码代码，不是"基址算错"，而是
  **绑定地址与 `FWUP0014` 这版构建不符**（`FM_XPP` 要么面向另一版 XE3 主固件，要么其
  app 绑定表在安装时被 ffboot 改写；本仓库现有素材无法区分）。

### 0x6100 协议（FM_XPP 自证部分）

- 发送侧（`file 0x1BCBC`，VA `0x2EF44A4`）：在 `0x02FA953C` 的 16×12B 槽表里原子占槽
  `{state, seq, arg}`，组 `msg = {u32 0x6100, u32 idx|(seq<<4), u32 0}`，`r0=&msg`，
  `blx [0xD04888]`；成功 `0x02FA9530++`。
- 接收/回执侧（`file 0x1BE9C` 大函数内，两处 `cmp #0x6100`：file 0x1BF48、0x1C040）：
  队列记录 `r4 = {word0=tag, word1=idx|seq<<4, half8}`；命中 `0x6100` 时取 `word1 & 0xF` 得槽号，
  `slot = 0x02FA953C + 12*idx`，用 `ldrex/strex` 把处于状态 2 的槽收回（`0x2FA94EC` 等计数），
  另一分支检查 `word1 == 0x0FFFFFF0`、比对 `0x02FA9514/0x2FA9508` 等状态。
  → `0x6100` 是**请求标签**，app 处理完后以同标签记录回到 FM_XPP 的队列处理循环里。
- 在 XE3 其他段（s1/s2/s3/s4/s8 与已解码的 s5/s6）都搜不到 `movw/movt/cmp #0x6100` 立即数，
  说明接收端不是按该立即数分发（可能是按表/结构入口调用，或 app 只是转发到 XPP 硬件）。

## 3. GFX 50R：无 FM 框架

- `GXUP0002.DAT`（`inv` 后 53,544,208 B）：`FMBPATCH / FMDU / FMBR / OUTC / FM_XPP` 命中数全为 **0**。
- `gfx50r-tetss1.zip` 的 `ffboot.bin`（191,420 B）：同样无上述魔数；字符串有
  `A:\BOOT.LOG`、`G50RF08`，以及大量 `GVFF` + 浮点 3D-LUT 表（是另一套 mod，与 FM 无关）。
- 50R 段表（同样在 `0x1202C0`，同 0x24B/项，字段排布为 `[id, load, size, end, ?, dat_off, stored, ?, ?]`，
  其中 s5/s6 两项的第二个 flag 位为 0x20）给出 8 段，load/dat_off 对得上 `regions/` 里缓存的 8 个解码文件
  （section-5/6 为 method4，其余原样）。
- `COLOR CHROME EFFECT`（UTF-16）在 50R `inv` 里 34 处，最早 file `0x1B3AEB4`
  （同区还有 `WEAK/STRONG`）；但 8 段解码文件里 **`CHROME` 宽字符串 0 命中**，
  说明这些界面资源在整个 DAT 的 0x1AE0000..0x230000 区间（不在段表任何一项的覆盖内）。
  `xpp` 等 ASCII 命中只是巧合数据。

## 4. 对移植路线的影响与下一步

- **路线 A（50R 原生补丁，唯一可行的主线）**：在 50R 自己的 CC 实现上"复制一条 FX蓝"。
  需要三步，均未完成：
  1. 在 50R 段里找到 CC 的 entry 描述符/参数表落点（XE3 里对应 `0x2CE28/0x2CE84` 描述符 +
     `0x2F86258` 三元表 + `0x2F860D8` 二值表 + `0x2F86064` 模板）；50R 无字符串锚点，需先解 UI
     资源区定位菜单项 id → 反查设置项 → 反查 XPP 参数表。
  2. 在 50R 的 XPP 参数表里补 FX蓝 所需数值（FX蓝 在三元表/二值表里与 CC 是不同轴，可复用同一张表的
     另一组下标，需先确认 50R 有同构表）。
  3. 菜单资源补 `COLOR CHROME FX BLUE` / `FX BLUE` 两项，key/序号另起（XE3 用 index 3、key
     `color_chrome_fx_blue`）。
- **路线 B（复用 FM_XPP）**：需要先拿到与 `FM_XPP` 绑定的那份 XE3 app 构建（或确认 ffboot 是否
  在安装时改写 app 绑定表），否则 0xD04888 的真实行为无法确认；即便确认，50R 也没有 FM 装载层。

后续待办（优先级）：
1. 解 50R UI 资源区（`0x1AE0000..0x230000`），把 `COLOR CHROME EFFECT` 菜单项 id 与设置项反查出来；
2. 用该设置项 id 反查 50R 的 XPP 参数生成函数（找 `arg0/cc/fx` 三元表同构物）；
3. 再评估 50R 能否放下 FX蓝 的独立参数轴；若不能，评估"借 CC 的 STRONG 档塞 FX蓝 表"的降级方案。

## 5. 复现

```
python xfer/m4.py "C:/Users/luoli/Downloads/FWUP0014.DAT" 0x230268 xe3_s5.bin
python xfer/m4.py "C:/Users/luoli/Downloads/FWUP0014.DAT" 0x470268 xe3_s6.bin
python xfer/disx.py 0xD04840 0x80
python xfer/apprefs.py | head -60
```
