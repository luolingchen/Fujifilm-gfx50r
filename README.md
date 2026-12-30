# Fujifilm GFX 50R — Color Chrome FX Blue 移植逆向分析

本仓库记录把 **X-E3 第三方固件包 XE3-B-2 中的「彩色FX蓝色」（Color Chrome FX Blue / FX蓝）** 功能
逆向并移植到 **GFX 50R** 的研究过程与产物。

> 仓库**只包含**分析笔记与脚本，不包含任何厂商或第三方固件二进制。

## 目录结构

| 路径 | 内容 |
|------|------|
| `analysis/fxblue_findings.md` | 总览笔记：容器骨架、修正后的映射、字符串与引用点、下一步 |
| `analysis/ffboot_apply_loop.md` | **任务 1**：ffboot 的 FMBPATCH 应用循环 + FM_XPP 真实装载图（32 条记录全表、flags 语义、地址约束） |
| `analysis/fxblue_vs_cc_entry.md` | **任务 2**：FX蓝 `color_chrome_fx_blue_entry` vs CC效果 `color_chrome_effect_entry` 描述符逐字段对照 |
| `analysis/fxblue_param_chain.md` | **任务 3**：OFF/WEAK/STRONG → BSS 槽 → 通知位 → still-pass 三元查表 → XPP 参数块（0xE4 B）全链路 |
| `analysis/ffboot_hi.txt` | ffboot.bin 高区（加载器）ARM 反汇编 |
| `analysis/ffboot_dis.txt` | ffboot.bin 低区反汇编片段 |
| `scripts/` | 分析脚本（分段重建、字面量→字符串引用、数据表解析、ffboot 带注释反汇编） |

## 已确认要点

1. **原厂固件没有这个功能**：X-E3 v1.32 (FWUP0014.DAT) 与 GFX 50R (GXUP0002.DAT) 全盘都只有
   `彩色效果` / `COLOR CHROME EFFECT`，不存在任何 `FX` / `FX BLUE` 字符串。
2. **功能来自 XE3-B-2 的 `FM_XPP.BIN`**（233,400 B），第三方功能注册框架（FMBPATCH / FMDU / FMBR / OUTC），
   里面同时注册了 `color_chrome_effect`（CC效果）与 `color_chrome_fx_blue`（FX蓝）两个菜单项。
3. **装载图（已修正）**：外层 FMBPATCH → FMDU（2 个子块 FMBPATCH）→ 主块 `0x188`：
   - 头 0x80；`+0x34/+0x3C` = 12B/20B 记录表偏移，`+0x40` = 20B 记录数 = **32**（file 0x208..0x488）
   - 记录格式 `[addr, len, aux, fileoff, flags]`；flags：`5` 代码有载荷 / `4` 数据有载荷 / `13` / `12` 零填充（BSS）
   - `+0x44=0x300, +0x48=0x7390` → FMBR 段（file 0x488..0x7818，含 boot 补丁代码）
   - `+0x50=0x7690, +0x54=0x317A0` → 载荷区（file 0x7818..0x38FB8，`payload = 0x7818 + fileoff`）
   - 线性映射：**rec0 代码 `runtime = file + 0x02ED87E8`**，**rec1 只读数据 `runtime = file + 0x2F529B0`**，
     rec26 BSS `0x02F925D0..0x02FF1E64`（0x5F894 B，运行时清零）
4. **FX蓝 vs CC效果**：同组（group 1）、同类型（0x00020000）、共用选项 `OFF/WEAK/STRONG` 与 `effect` 键；
   差异只在键名/序号（2 vs 3）、两处 UI 标签、两条回调链（file 0x28C30/0x28E58 vs 0x28C40/0x28EC4）；
   值槽分别是 **CC效果 `0x02FACAD8`、FX蓝 `0x02FACAD4`**（`0x02FA9524..3C` 属于 0x6100 派发模块，不是值槽）。
5. **still-pass 钩子已定位**：`"fm_enroll_color_chrome_still_pass"` → 命名模块注册表 file 0x2D618，
   处理体 file 0x28C9C，上下文 BSS 0x02FACA60。
6. **档位 → 图像参数**：档位只存在两个 BSS 字里；变更走 0x28D58 → 0x2EF55E4 → 0x2EF50C0
   置掩码位 `0x02F91894` bit0；真正的参数由 still-pass 提交 0x28F64 调 0x2EF9C20
   按 `[arg0][cc][fx]` 查三元表（6 个 `(enable,amount)`）＋二值表（12×s16）拼出 0xE4 字节块，
   由 0x2EF9420 拷进 `ctx+0x10400`。详见 `analysis/fxblue_param_chain.md`。

## 进行中

- [x] ffboot 的 FMBPATCH 应用循环（flags 语义、无载荷区、载荷落点）
- [x] 入口注册函数群（`0x1BA9C..0x1C2E4`）还原 FX蓝 vs CC效果 描述符差异
- [x] 定位 `fm_enroll_color_chrome_still_pass` 的引用点
- [x] 读 file 0x28C30..0x28F00，恢复 `effect ∈ {off,weak,strong}` → 图像参数的落地链
- [x] 确认 A/B 两组 BSS 槽位与 FX蓝/CC效果 的对应关系（`0x02FACAD4` = FX蓝，`0x02FACAD8` = CC效果）
- [ ] 确认 `0x6100` 消息在 XE3 主固件（`0xD04888`）的消费者；`0x2EF9C20` 的 `arg0` 语义
- [ ] 确认 GFX 50R 图像管线能否承接 `color_chrome_fx_blue` 参数（50R 是否只有 CC效果 一项）

## 复现前提

需要本机具备（不入库）：
- `FWUP0014.DAT`（X-E3 v1.32）
- `GXUP0002.DAT`（GFX 50R 固件）
- `XE3-B-2.zip`、`gfx50r-tetss1.zip`、`xe350-r1.zip`（第三方 mod 包）

脚本里的路径为作者本机绝对路径，按需修改（`xfer/xe3b2_fmxpp.bin` = 从 XE3-B-2 解出的 FM_XPP.BIN）。
