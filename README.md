# Fujifilm GFX 50R — Color Chrome FX Blue 移植逆向分析

本仓库记录把 **X-E3 第三方固件包 XE3-B-2 中的「彩色FX蓝色」（Color Chrome FX Blue / FX蓝）** 功能
逆向并移植到 **GFX 50R** 的研究过程与产物。

> 仓库**只包含**分析笔记与脚本，不包含任何厂商或第三方固件二进制。

## 目录结构

| 路径 | 内容 |
|------|------|
| `analysis/fxblue_findings.md` | 阶段一结论：FM_XPP.BIN 容器结构、代码区地址映射、FX蓝字符串/引用点 |
| `analysis/ffboot_hi.txt` | ffboot.bin 高区（加载器）ARM 反汇编 |
| `analysis/ffboot_dis.txt` | ffboot.bin 低区反汇编片段 |
| `scripts/` | 一次性分析脚本（字符串提取、段表解析、movw/movt 常量扫描等） |

## 已确认要点

1. **原厂固件没有这个功能**：X-E3 v1.32 (FWUP0014.DAT) 与 GFX 50R (GXUP0002.DAT) 全盘都只有
   `彩色效果` / `COLOR CHROME EFFECT`，不存在任何 `FX` / `FX BLUE` 字符串。
2. **功能来自 XE3-B-2 的 `FM_XPP.BIN`**（233,400 B），这是一套第三方功能注册框架（FMBPATCH / FMDU / OUTC），
   里面同时注册了 `color_chrome_effect`（CC效果）与 `color_chrome_fx_blue`（FX蓝）两个菜单项。
3. 容器解析：`FMDU` → 主块 `FMBPATCH`，`0x218` 起 31 条 20 字节记录 `[type, addr, len, pad, fileoff]`；
   代码区文件偏移 ↔ 运行时地址映射 `runtime = file_offset + 0x02EDFB18`。
4. 关键字符串与代码引用点见 `analysis/fxblue_findings.md`。

## 进行中

- [ ] ffboot 的 FMBPATCH 应用循环（t=4/5/13 语义、rec25 无载荷区、尾部区落点）
- [ ] 入口注册函数群（`0x1BA9C..0x1C2E4`）还原 FX蓝 vs CC效果 描述符差异
- [ ] 定位 `fm_enroll_color_chrome_still_pass` 的 still-pass 处理
- [ ] 确认 GFX 50R 图像管线能否承接 `color_chrome_fx_blue` 参数

## 复现前提

需要本机具备（不入库）：
- `FWUP0014.DAT`（X-E3 v1.32）
- `GXUP0002.DAT`（GFX 50R 固件）
- `XE3-B-2.zip`、`gfx50r-tetss1.zip`、`xe350-r1.zip`（第三方 mod 包）

脚本里的路径为作者本机绝对路径，按需修改。
