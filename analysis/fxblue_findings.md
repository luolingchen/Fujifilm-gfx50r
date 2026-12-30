# XE3-B-2 FM_XPP.BIN — FX蓝（Color Chrome FX Blue）剥离线 工作笔记

数据源：`XE3-B-2.zip` → FM_XPP.BIN (233,400 B = 0x38FB8)
参照：ffboot.bin (67,072 B)，xe350-r1.zip（同框架、无 FX蓝）

> **2024 修订版**：论文式的详细内容见
> - [`ffboot_apply_loop.md`](ffboot_apply_loop.md) —— 任务 1：ffboot 的 FMBPATCH 应用循环 + 真实装载图
> - [`fxblue_vs_cc_entry.md`](fxblue_vs_cc_entry.md) —— 任务 2：FX蓝 vs CC效果 描述符对照
>
> 本文件只保留"已确认的骨架"和修正说明。

## 0. 对上一版结论的修正（重要）

| 旧结论 | 修正 | 依据 |
|---|---|---|
| 记录表从 0x218 起 31 条，`[type,addr,len,pad,fileoff]` | 从 **0x208 起 32 条**，字段顺序 `[addr,len,aux,fileoff,flags]` | ffboot file 0x1CF8 的解析循环 + 逐段铺满校验 |
| 代码区 `runtime = file + 0x02EDFB18` | **rec0: `file + 0x02ED87E8`**；rec1: `file + 0x2F529B0` | 载荷区起点 = file 0x7818（不是 0x4E8），见下 |
| 0x4E8 起是代码区载荷 | 0x4E8..0x7818 是 **FMBR 段里的 boot 补丁代码**；载荷区从 file 0x7818 起 | 块头 +0x50=0x7690 / +0x54=0x317A0，与头字段 +0x44=0x300 / +0x48=0x7390 首尾相接 |
| `0x2FA9xxx` 是字符串地址（D=0x2F764C8 平移而来）| 它们是 **rec26 BSS 里的运行期槽位**；字符串本体在 rec1，`0x02F859C4` = `"color_chrome_fx_blue_entry"` | 修正映射后 121 个 literal 全部精确命中字符串起点 |
| rec25 `0x02F925D0 len 0x5F894` "无载荷" | flags bit3=1 = 运行时清零（BSS）；本文件最大的一块运行期对象区 | ffboot flag 校验 `bic r0,r0,#0xD` |

## 1. 容器结构（已确认）

```
0x000 FMBPATCH 外层头 0x80（magic / 0x38FB8 总长 / 0x08B630E7 校验和 / "XE3-132DU"）
0x080 FMDU：+0x84 1, +0x88 2, +0x8C 1, +0x90 0xA4, +0x94 0xE4, +0x98 2, +0x9C 0x188, +0xA0 0x38E30
0x0A4 FMBPATCH 子块 1 (0xE4)
0x188 FMBPATCH 子块 2 (0x38E30) ← 主块
  +0x000 头 0x80：+0x0C=0x80, +0x10=0x38E30, +0x14=0x8261E14F, +0x1C="XE3-132D2",
                  +0x34=0x80(12B表off), +0x38=0(12B表n), +0x3C=0x80(20B表off), +0x40=0x20(n=32),
                  +0x44=0x300(FMBR off), +0x48=0x7390(FMBR len), +0x4C=0x24000, +0x50=0x7690(payload off),
                  +0x54=0x317A0(payload size)
  +0x080 32 × 20B 记录（file 0x208..0x488）
  +0x300 FMBR (0x7390, file 0x488..0x7818)：FMBR 头 + OUTC×3 + boot 补丁代码(0x4E8 起)
  +0x7690 载荷区 (0x317A0, file 0x7818..0x38FB8)
```

## 2. 记录格式与语义（已确认）

`[addr][len][aux][fileoff][flags]`，payload 绝对位置 = `0x7818 + fileoff`（flags bit3=0 时）：

- flags 只允许 4 值：`5`=代码有载荷、`4`=数据有载荷、`13`=代码语义零填充、`12`=数据语义零填充
  （bit2=有效段、bit3=无载荷/清零、bit0=可执行）
- addr 必须 > 0x02EDFFFF，且 [addr, addr+len) 整体落在 `0x02EE0000..0x02F70000` 或 `0x02F70000..0x03100000`
- 载荷约束：`aux+len <= 0x317A0`、`fileoff+len <= 0x317A0`
- 32 条记录展开表见 `ffboot_apply_loop.md` §3

关键线性映射：
```
rec0 代码   0x02EE0000..0x02F05E38  runtime = file + 0x02ED87E8   (file 0x7818..0x2D650)
rec1 只读数 0x02F80000..0x02F89D7C  runtime = file + 0x02F529B0   (file 0x2D650..0x373CC)
rec26 BSS   0x02F925D0..0x02FF1E64  (0x5F894 B, 运行时清零)
```

## 3. FX蓝相关字符串（file → runtime = file + 0x02F529B0）

```
0x32D44 "color_chrome_effect"            0x02F856F4
0x32D58 "color_chrome_fx_blue"           0x02F85708
0x33004 "CHROME FX BLUE"                 0x02F859B4
0x33014 "color_chrome_fx_blue_entry"     0x02F859C4
0x33030 "color_chrome_effect_entry"      0x02F859E0
0x3304C "COLOR CHROME EFFECT"            0x02F859FC
0x33060 "CHROME"                         0x02F85A10
0x33068 "COLOR CHROME FX BLUE"           0x02F85A18
0x33080 "FX BLUE"                        0x02F85A30
0x33088 "fm_enroll_color_chrome_still_pass" 0x02F85A38
0x330AC OFF / 0x330B0 WEAK / 0x330B8 STRONG
0x330C0 "color-chrome" / 0x330D0 effect / 0x330D8 off / 0x330DC weak / 0x330E0 strong
UTF-16 池：0x31AA6/0x31AAE "FX蓝"，0x31AB6/0x31AC0 "CC效果"，0x31ACA 关 / 0x31ACE 强 / 0x31AD2 弱 / 0x31ADA 开
```

## 4. 引用关系（修正后）

- 设置键 `"color_chrome_fx_blue"`：20 处 literal（值均为 0x02FA9220，**BSS 槽**，`orr #1/#2` 位标记），
  指令 site 与旧笔记一致（file 0x128B0 … 0x17C24，约 8 个函数）；
- entry 名字符串各只有 1 个静态引用点：
  - `"color_chrome_effect_entry"` → file 0x2CE74（描述符块 0x2CE60..）
  - `"color_chrome_fx_blue_entry"` → file 0x2CED0（描述符块 0x2CEB8..）
- 设置表（file 0x33B6C，16B/项）：`color_chrome_effect` id=2、`color_chrome_fx_blue` id=3，
  同为 group 1 / type 0x00020000；分组表（0x33ADC，12B/项）`color_chrome` = `{ "COLOR CHROME", 首项 2, 2 项 }`
- UI 描述符（file 0x34CA0 / 0x34CB4）：两 entry 共用选项表 `OFF/WEAK/STRONG`（0x34CE0）与 `effect` 键
- 运行期槽（rec26 BSS）：`0x02FA94DC`(+0xC 计数)、`0x02FA94F8`(提交标志)、
  `0x02FA9524/0x02FA952C` 与 `0x02FA9530/0x02FA953C`（两组对称槽，后者含 16×12B 原子表）
- `fm_enroll_color_chrome_still_pass` 的引用已找到：file 0x2D618，属"命名模块注册表"
  （file 0x2D5B0 起，16B/项 `{fn, bss_ctx, name, flag}`），处理体 = file 0x28C9C

## 5. 下一步

1. 读 file 0x28C30..0x28F00（runtime 0x02F01418..0x02F016E8，4 个函数）恢复 `effect ∈ {off,weak,strong}`
   到图像参数的落地链（still-pass 改什么）；
2. 确认 A/B 两组 BSS 槽位与 FX蓝/CC效果 的对应关系（模块初始化时的写入顺序）；
3. `xpp_assignments`（字符串 file 0x32F98 → 0x02F85A48）中两条 entry 的 assignment 差异；
4. 对齐 50R（GXUP0002.DAT）：确认 50R 只有 CC效果 一项、FX蓝 需插入的表的容量与挂点。
