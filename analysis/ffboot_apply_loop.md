# 任务 1：ffboot 的 FMBPATCH 应用循环 + FM_XPP.BIN 真实装载图

数据源：`XE3-B-2.zip` 内的 `FM_XPP.BIN`（233,400 B = 0x38FB8）与 `ffboot.bin`（67,072 B）。
ffboot 的 RAM 映射：`ram = file + 0x1F638`（下文 ffboot 的函数同时给 file 偏移与 RAM 地址）。

> 本文修正了上一版结论中的三处错误（记录表起点、记录字段顺序、载荷区起点），
> 修正后的装载图经过三重自校验：**逐段无重叠铺满** + **32 条记录地址完全合法** +
> **121 个码内 literal 精确落在可打印字符串起点**。

---

## 0. 结论速览

| 项 | 结论 |
|---|---|
| 记录表位置 | 块内 `+0x80`（file `0x208`），32 条 × 20 B = `0x280`，止于 file `0x488` |
| 记录字段顺序 | `[addr][len][aux][fileoff][flags]`（**flags 在最后**，不是 type 在最前） |
| 载荷区起点 | 块内 `+0x7690`（file `0x7818`），长度 `0x317A0`，恰好铺到文件尾 `0x38FB8` |
| flags 语义 | 位掩码，只允许 bit0/bit2/bit3（ffboot 用 `bic r0,r0,#0xD` 直接判非法）|
| 代码段映射 | rec0: `runtime = file + 0x02ED87E8`；rec1: `runtime = file + 0x02F529B0` |
| BSS 区（无载荷）| rec2..rec31 中 flags=12/13 的 14 个段；最大一块 rec26 = `0x02F925D0..0x02FF1E64`（0x5F894 B）|
| 尾区"字符串区" | 实际是 rec1 载荷（`0x02F80000..0x02F89D7C`）里的只读数据，`runtime = file + 0x02F529B0` |
| rec26 无载荷 | 不是"文件里没放"，而是 flags bit3=1：**运行时整个区间被清零**，运行时对象全建在这里 |

---

## 1. 文件顶层结构（已逐字节验证）

```
file 0x000  FMBPATCH  外层头 0x80
   +0x08  u16=1, u16=2        (ffboot 校验 1 / 2)
   +0x0C  u32=0x80            (头长)
   +0x10  u32=0x38FB8         (总长 = 文件长度，ffboot 校验 == 长度)
   +0x14  u32=0x08B630E7      (校验和，ffboot 用 ~CRC 校验)
   +0x18  u16=1, u16=0x8000
   +0x1C  "XE3-132DU"         (名字，ffboot 字面量逐字节比较)
file 0x080  FMDU
   +0x84  1, +0x88 2, +0x8C 1
   +0x90  0xA4   (子块 1 偏移)
   +0x94  0xE4   (子块 1 大小)
   +0x98  2      (子块数)
   +0x9C  0x188  (子块 2 偏移)
   +0xA0  0x38E30(子块 2 大小)      → 0xA4+0xE4=0x188，0x188+0x38E30=0x38FB8 ✓
file 0x0A4  FMBPATCH  子块1 (0xE4)
file 0x188  FMBPATCH  子块2 (0x38E30)  ← 主块
```

### 主块（file 0x188 起）= 内层 FMBPATCH

头 0x80 字节：
```
+0x08  u16=1, u16=1     (+0xA 决定尾部零区大小: 0→+0x58..+0x80, 1→+0x64..+0x80)
+0x0C  0x80             (头长)
+0x10  0x38E30          (块长)
+0x14  0x8261E14F       (校验和)
+0x18  u16=1            (必须==1)
+0x1C  "XE3-132D2"      (名字；+0x1A 必须==0)
+0x34  0x80             12 字节记录表偏移
+0x38  0x00             12 字节记录数（本包为 0）
+0x3C  0x80             20 字节记录表偏移
+0x40  0x20             20 字节记录数（32）
+0x44  0x300            FMBR 段偏移
+0x48  0x7390           FMBR 段长（0x300+0x7390 = 0x7690）
+0x4C  0x24000          (ffboot 外层强制校验 == 0x24000)
+0x50  0x7690           载荷区偏移（紧接 FMBR 之后）
+0x54  0x317A0          载荷区大小（0x7690+0x317A0 = 0x38E30 = 块长 ✓）
+0x58..+0x7F           全 0（ffboot 校验 0x64..0x80 为 0）
```

### 段布局（块内偏移）

| 块内偏移 | 长度 | 内容 |
|---|---|---|
| 0x000 | 0x080 | 头 |
| 0x080 | 0x280 | 32 × 20 字节记录表（file 0x208..0x488）|
| 0x300 | 0x7390 | FMBR 段（file 0x488..0x7818）：FMBR 头 + OUTC + 一段可执行的 boot 补丁代码（0x4E8 起是合法 ARM）|
| 0x7690 | 0x317A0 | 载荷区（file 0x7818..0x38FB8）：各记录的原始镜像；**只读数据（字符串/表）也在其中** |

---

## 2. 记录格式与语义（ffboot file 0x1CF8 = RAM 0x21330 解析）

每条 20 字节：

```
+0x00 u32 addr    运行时目标地址
+0x04 u32 len     长度
+0x08 u32 aux     第二偏移（本包恒 0；ffboot 要求 aux+len <= 载荷区大小）
+0x0C u32 fileoff 相对载荷区(0x7690)的偏移（ffboot 要求 fileoff+len <= 载荷区大小）
+0x10 u32 flags   类型/属性位
```

ffboot 对 flags 的校验（file 0x20E64 附近）：

```
bics r0, r0, #0xD      ; 清掉 bit0|bit2|bit3 后必须为 0
bne  error
tst  flags, #8         ; bit3=1 → 跳过载荷检查（无文件载荷，运行时清零）
beq  check_payload
tst  flags, #4         ; bit3=1 时 bit2 也必须为 1，否则报错
bne  ok
→ 报错
```

因此 flags 只有 4 种合法值：

| flags | 二进制 | 含义 | 本包条数 |
|---|---|---|---|
| 5 | 0101 | **代码段，有文件载荷**（bit0=可执行，bit2=有效段，bit3=0）| 14 |
| 4 | 0100 | **数据段，有文件载荷**（bit0=0）| 4 |
| 13 | 1101 | 代码语义但**无载荷**（bit3=1 → 运行时清零）| 13 |
| 12 | 1100 | 数据语义但**无载荷**（BSS）| 1 |

地址约束（file 0x20E68 起）：

```
addr > 0x02EDFFFF                                  ; 必须在 bootloader 链接区之上
[addr, addr+len) 必须整体落在
    A 区 0x02EE0000 .. 0x02F70000  或
    B 区 0x02F70000 .. 0x03100000
（不允许跨 0x02F70000 边界；addr+len 不允许越过 0x03100000）
```

`0x02F70000` 是 ffboot 里硬编码的分界（字面量 `0x02F70000`，见 file 0x1A80）。
A 区 = FM_XPP 自己的 image，B 区 = 另一块运行域（rec27..31 的数据/BSS 落在 0x02F70000..0x02F73618）。

---

## 3. 32 条记录全表（修正后）

`file = 0x7818 + fileoff`（flags bit3=1 时无载荷）。

| # | flags | addr | len | fileoff | file | 类型 |
|---|------|------|-----|---------|------|------|
| 0 | 5 | 0x02EE0000 | 0x25E38 | 0x00000 | 0x007818 | 代码（rec0）|
| 1 | 5 | 0x02F80000 | 0x09D7C | 0x25E38 | 0x02D650 | 只读数据（"GVFF" 头 + 字符串/表）|
| 2 | 13 | 0x02F89D7C | 0x00294 | 0 | - | BSS |
| 3 | 5 | 0x02F8A010 | 0x00094 | 0x2FBB4 | 0x0373CC | 代码桩 |
| 4 | 13 | 0x02F8A0A4 | 0x00294 | 0 | - | BSS |
| 5 | 5 | 0x02F8A338 | 0x00024 | 0x2FC48 | 0x037460 | 代码桩 |
| 6 | 13 | 0x02F8A35C | 0x00294 | 0 | - | BSS |
| 7 | 5 | 0x02F8A5F0 | 0x000E4 | 0x2FC6C | 0x037484 | 代码桩 |
| 8 | 13 | 0x02F8A6D4 | 0x00294 | 0 | - | BSS |
| 9 | 5 | 0x02F8A968 | 0x000E4 | 0x2FD50 | 0x037568 | 代码桩 |
| 10 | 13 | 0x02F8AA4C | 0x00294 | 0 | - | BSS |
| 11 | 5 | 0x02F8ACE0 | 0x00134 | 0x2FE34 | 0x03764C | 代码桩 |
| 12 | 13 | 0x02F8AE14 | 0x00294 | 0 | - | BSS |
| 13 | 5 | 0x02F8B0A8 | 0x0001C | 0x2FF68 | 0x037780 | 代码桩 |
| 14 | 13 | 0x02F8B0C4 | 0x02348 | 0 | - | BSS |
| 15 | 5 | 0x02F8D40C | 0x00004 | 0x2FF84 | 0x03779C | 代码桩 |
| 16 | 13 | 0x02F8D410 | 0x0020C | 0 | - | BSS |
| 17 | 5 | 0x02F8D61C | 0x00004 | 0x2FF88 | 0x0377A0 | 代码桩 |
| 18 | 13 | 0x02F8D620 | 0x04130 | 0 | - | BSS |
| 19 | 5 | 0x02F91750 | 0x00320 | 0x2FF8C | 0x0377A4 | 数据/桩 |
| 20 | 13 | 0x02F91A70 | 0x00298 | 0 | - | BSS |
| 21 | 5 | 0x02F91D08 | 0x00100 | 0x302AC | 0x037AC4 | 数据/桩 |
| 22 | 13 | 0x02F91E08 | 0x00308 | 0 | - | BSS |
| 23 | 5 | 0x02F92110 | 0x00178 | 0x303AC | 0x037BC4 | 数据/桩 |
| 24 | 13 | 0x02F92288 | 0x00330 | 0 | - | BSS |
| 25 | 5 | 0x02F925B8 | 0x00018 | 0x30524 | 0x037D3C | 表项 |
| 26 | 13 | 0x02F925D0 | 0x5F894 | 0 | - | **主 BSS**（运行时对象/全局全在此区）|
| 27 | 4 | 0x02F72000 | 0x0016C | 0x3053C | 0x037D54 | 数据 |
| 28 | 4 | 0x02F73000 | 0x00618 | 0x306A8 | 0x037EC0 | 数据 |
| 29 | 4 | 0x02F71000 | 0x00A60 | 0x30CC0 | 0x0384D8 | 数据 |
| 30 | 4 | 0x02F70000 | 0x00080 | 0x31720 | 0x038F38 | 数据 |
| 31 | 12 | 0x02F70080 | 0x00890 | 0 | - | BSS |

自校验：
- 载荷长度累加：`0x25E38+0x9D7C+0x94+0x24+0xE4+0xE4+0x134+0x1C+4+4+0x320+0x100+0x178+0x18+0x16C+0x618+0xA60+0x80 = 0x317A0` ✓ 与头字段 +0x54 完全相等；
- 最大 fileoff+len = `0x31720+0x80 = 0x317A0`，对应 file `0x38FB8` = 文件尾 ✓；
- BSS 段与有载荷段彼此不重叠，交错排布（0x294 间隔规律）✓；
- 语义自校验：`rec0 runtime = file + 0x02ED87E8` 时，code 里 121 个 literal 解析后**全部**落在可打印字符串起点（例：file `0x2CED0` 的 `0x02F859C4` → `"color_chrome_fx_blue_entry"`，`0x33014 + 0x2F529B0`）✓。

### 关键映射（修正，替换旧笔记里的 0x02EDFB18 / 0x2F764C8）

```
rec0 (代码)   runtime = file + 0x02ED87E8      file 0x07818 → 0x02EE0000
                                             file 0x1BA00 → 0x02EF41E8
rec1 (只读数) runtime = file + 0x02F529B0      file 0x2D650 → 0x02F80000
                                             file 0x33014 → 0x02F859C4
BSS rec26    0x02F925D0 .. 0x02FF1E64  （0x5F894 B，运行时清零）
```

> 旧笔记里"`runtime = file + 0x02EDFB18`"只对 rec0 的 *file 0x4E8* 附近巧合成立；
> 那时把载荷区起点误当成 0x4E8（其实是 FMBR 段里的 boot 补丁代码），
> 又把 `0x2FA9xxx` 用 `D=0x2F764C8` 平移出字符串（纯属巧合）：它们实际是 rec26 的 BSS 地址。

---

## 4. ffboot 的应用调用链（file 0x1378 → 0x1CF8）

```
fmbpatch_stage_load()            ; 把 FMBPATCH 块搬进 0x03000000 暂存区（1MB，0x03000000..0x03100000）
  └─ fmbpatch_apply_outer()      ; file 0x1378 (RAM 0x209B0)
       1) 选择"补丁 Profile"：table 0x22228 / 0x221A8 各 16 条 (addr,expect) 对照
          · 命中表1 → profile 1：name "XE3-132D1"，表 0xD02800 + 0x22314/0x22320
          · 命中表2 → profile 2：name "XE3-132D2"，表 0xD028E0 + 0x222A8/0x222B4
       2) 校验外层头：magic "FMBPATCH"、name "XE3-132DU"、+0x08==1、+0x0A==2、
          +0x0C==0x80、+0x10==块长、+0x14==~CRC、+0x18==1、+0x1A==0x8000
       3) 校验 FMDU（0x03000080）= "FMDU"、+0x84==1、+0x88==2、+0x8C==1、
          +0x98==子块数(2)、偏移/长度必须首尾相接（+0x90/+0x94/+0x9C/+0xA0）
       4) 对每个子块：算 ~CRC → 递归 fmbpatch_apply_inner(ptr,len,name,out)
       5) 校验 inner 写回的 FMB_INFO：
          +0x14(12B表计数)==0、+0x24(FMBR 长)<=0xF000、+0x28==0x24000、+0x2c==3、
          +0x40==0 ; 然后逐条记录再做一次地址区间合法性校验
       6) 退出前 memset(0x03000000, 0, 0x100000) + cache 维护(0x220f8)
          → 暂存区里的整块 FMBPATCH 会被清零，只有被拷到各目标段的 image 留下
  └─ fmbpatch_apply_inner(block,len,name,FMB_INFO*)   ; file 0x1CF8 (RAM 0x21330)
       1) 校验内层头（见 §1）：magic / 头长 0x80 / 块长 / ~CRC / +8==1 / +0x18==1 /
          +0x1A==0 / 名字==name / 0x64..0x80 为 0
       2) 读 9 个段字段（+0x34..+0x54）
       3) 扫 12B 表（count = +0x38，本包 0 条）
       4) 扫 20B 记录表（count = +0x40，32 条）：逐条做 flags / len / aux / fileoff /
          地址区间校验（见 §2），越界即返回负错误码（-9/-10 等）
       5) 解析 FMBR 段（magic "FMBR"，file 0x488）：OUTC 子表（3 条）→ 得到
          +0x28=0x24000(保留区大小) / +0x2c=3(OUTC 条数) 等
       6) 把整段信息写回 FMB_INFO：+0x00 ptr, +0x04 len, +0x10 12B表 off=0x80,
          +0x14 count12=0, +0x18 20B表 off=0x80, +0x1c count20=0x20, +0x20 FMBR off=0x300,
          +0x24 FMBR len=0x7390, +0x28 0x24000, +0x2c 3, +0x34 payload off=0x7690,
          +0x38 payload size=0x317A0, +0x3c..+0x44 = 0
```

### 载荷如何落到目标地址

外层在记录校验通过后（file 0x20EFC 起）用每条记录的 `fileoff/len` 定位
`0x03000000 + payload_off + fileoff`，配合 `0x22160`(读 u32)/`0x1CA8`(拷贝) 完成搬运；
搬运完成后由 0x220c8 做收尾（提交 / cache 维护）。flags bit3=1 的段不搬运，
其目标区间在装载前被 ffboot 的 `memset(0x03000000,0,0x100000)` 逻辑之外的独立清零覆盖
（这就是 rec26 那 391 KB BSS 的来历）。

### 附：这个"BSS"对 FX蓝 逆向的意义

- `0x02FA9220`（旧笔记当成 "color_chrome_fx_blue" 字符串）实为 **rec26 BSS 中的全局位标记**，
  运行时才由函数建立；
- `0x02FA94DC` / `0x02FA94F8` / `0x02FA9524` / `0x02FA952C` / `0x02FA9530` / `0x02FA953C` 同理，
  都是 rec26 里的运行期对象槽；
- 字符串本体在 rec1 载荷（`0x02F80000` 起，"GVFF" 头），用 `rec1 runtime = file + 0x2F529B0` 换算。

复现脚本：`scripts/segx.py`（分段重建 + 铺满校验）、`scripts/layout2.py`（两种载荷起点假设的字面量命中对比）、
`scripts/strrefs.py`（literal→字符串引用点）、`scripts/tbl.py`（数据表解析打印）、`scripts/ffa.py`（ffboot 带注释反汇编）。
