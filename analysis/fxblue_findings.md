# XE3-B-2 FM_XPP.BIN — FX蓝（Color Chrome FX Blue）剥离线 工作笔记

数据源：C:/Users/luoli/Downloads/XE3-B-2.zip → FM_XPP.BIN (233,400 B = 0x38FB8)
参照：ffboot.bin (67,072 B)，xe350-r1.zip（同框架、无 FX蓝）

## 1. 容器结构（已确认）

- 0x000 FMBPATCH 头部（外层），0x01C "XE3-132DU"
- 0x080 FMDU，2 个块：
  - idx1: off 0xA4 size 0xE4（FMBR+OUTC 小桩，结尾 0x184 `bx lr`）
  - idx2: off 0x188 size 0x38E30（主块，到文件尾 0x38FB8）
- 主块 FMBPATCH 头 0x80 字节，关键字段：
  - 0x1D0=0x7390, 0x1D4=0x24000, 0x1D8=0x7690, 0x1DC=0x317A0（4 个内部段起点）
  - 0x208 = 0x02EE0000（代码区加载基址），0x20C = 0x25E38（代码区大小）
- 0x218 起 31 条记录，步长 20 字节：`type, addr, len, pad, fileoff`
  - t=5（14 条，代码/桩），t=13（0x0D，13 条，浮点几何表），t=4（4 条，数据表）
  - 多个 t=5/t=4 记录 fileoff=0（无文件载荷：如 rec25 addr 0x02F925D0 len 0x5F894 = 391KB）
  - 目标地址覆盖 0x02F70000 .. 0x02FF1E64

## 2. 代码区地址映射（已确认）

`runtime_addr = file_offset + 0x02EDFB18`
- 校验：代码区文件 0x4E8 ↔ 0x02EE0000；代码区 literals 统计 730 次落在 0x02EE0000..0x02F05E38（=0x25E38）
- 数据/桩区 literals 815 次落在 0x02F80000..0x02FF1E64

## 3. FX蓝相关字符串（file 偏移）

UTF-16 中文池：
- 0x31AA6 / 0x31AAE "FX蓝"（×2）
- 0x31AB6 / 0x31AC0 "CC效果"（×2）
- 0x31ACA 关 / 0x31ACE 强 / 0x31AD2 弱 / 0x31ADA 开

ASCII 池：
- 0x32B65 "COLOR CHROME EFFECT" / 0x32B79 "COLOR CHROME" / 0x32B86 "COLOR CHROME FX BLUE"
- 0x32D44 "color_chrome_effect" / 0x32D58 "color_chrome_fx_blue"（设置键）
- 0x33004 "CHROME FX BLUE" / 0x33014 "color_chrome_fx_blue_entry"
- 0x33030 "color_chrome_effect_entry" / 0x3304C "COLOR CHROME EFFECT"
- 0x33060 "CHROME" / 0x33068 "COLOR CHROME FX BLUE" / 0x33080 "FX BLUE"
- 0x33088 "fm_enroll_color_chrome_still_pass"
- 0x330AC OFF / 0x330B0 WEAK / 0x330B8 STRONG
- 0x330C0 "color-chrome" / 0x330D0 "effect" / 0x330D8 off / 0x330DC weak / 0x330E0 strong

不存在：color_chrome_fx_blue_entity / *_still_pass 函数名（只在 ffboot/FM_XPP 全包内搜到上面这些）。

## 4. 代码引用点（file → runtime）

设置键 "color_chrome_fx_blue"：20 处 literal（池地址 0x12944/0x14F7C/0x161E0/0x16808/0x1786C/0x17F9C → 值 0x02FA9220）
指令 file：0x128B0, 0x128F4 | 0x14F20 | 0x15F3C, 0x16180, 0x161C0 | 0x16278, 0x1647C |
0x16994, 0x16A54, 0x16AB4, 0x16AD4, 0x16B00, 0x16B10, 0x16BC8, 0x16BEC | 0x170EC | 0x17508 |
0x17BE0, 0x17C24
→ 归入约 8 个函数：0x12848, 0x14EF4, 0x15EA8, 0x16218, 0x16890, ~0x16E??, ~0x173??, 0x179B0
用法形如：ldr r2,=0x02FA9220; ldr r3,[r2]; orr r3,r3,#1/#2; str r3,[r2]（全局位标记，非字符串比较）

入口名字符串引用：
- "color_chrome_fx_blue_entry" (0x02FA94DC)：0x1BBD0, 0x1C11C, 0x1C174
- "color_chrome_effect_entry" (0x02FA94F8)：0x1BAB8, 0x1BBE8, 0x1BBF8, 0x1BE50, 0x1C224
- "COLOR CHROME FX BLUE" (0x02FA9530)：0x1BD94, 0x1C088
- 用法形如：ldr r2,=X; ldr r3,[r2]; cmp r3,#0; ... ldrne r1,=Y; ldrne r3,[r1,#0xC]; addne r3,#1; strne r3,[r1,#0xC]（也是对象/计数器语义）

## 5. 尚未解决的关键疑点

字面量地址两义：
- 按 D=0x2F764C8 平移，0x33014→0x2FA94DC、0x33030→0x2FA94F8、0x33068→0x2FA9530、0x32D58→0x2FA9220，
  4 组字符串都精确对上；但代码把这些地址当"变量/计数器"读写（orr/inc）。
- 结论待定：要么 0x2FA9xxx 是 BSS 变量而字符串另存他处（D 为巧合，但概率极低），
  要么尾部字符串区在加载时被当作对象区复用/被重定位改写。
- 需要找到尾部区(0x32030..0x38FB8, 0x6F88 B)真正被搬到哪里：可能由 rec25(t5, 0x02F925D0, 0x5F894) 或 ffboot/loader 决定。

## 6. 下一步

1. 解析 ffboot 的 FMBPATCH 应用循环（t=4/5/13 语义 + BSS 区填充），确认 rec25 与尾部 0x6F88 的关系。
2. 从 0x1BA9C..0x1C2E4 的入口注册函数群还原"两种 entry 的差别"：
   color_chrome_fx_blue_entry vs color_chrome_effect_entry 字段差、选项值、绑定的 entity/回调。
3. 找 still-pass：字符串 "fm_enroll_color_chrome_still_pass" 的引用（当前未找到直接 literal 引用，可能在尾部数据表里）。
4. 对齐 50R：确认 50R 官方固件有没有对应入口/管线挂点（50R 同样无 FX BLUE 字符串）。
