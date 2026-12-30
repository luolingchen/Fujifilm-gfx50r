# 任务 2：FX蓝（color_chrome_fx_blue_entry）vs CC效果（color_chrome_effect_entry）描述符对照

数据源：`FM_XPP.BIN`（XE3-B-2 包）。映射按任务 1 修正后的装载图：
- rec0 代码段：`runtime = file + 0x02ED87E8`
- rec1 只读数据段：`runtime = file + 0x02F529B0`
- rec26 BSS：`0x02F925D0 .. 0x02FF1E64`

> ⚠️ **先纠正上一版笔记的错误**：
> 上一版把 `0x02FA9220 / 0x02FA94DC / 0x02FA94F8 / 0x02FA9530 …` 用 `D = 0x2F764C8`
> 平移成了 `"color_chrome_fx_blue" / "color_chrome_fx_blue_entry" / "color_chrome_effect_entry" / "COLOR CHROME FX BLUE"`
> 等字符串地址。修正装载图后可以确认：**这些地址全部落在 rec26 的 BSS 里（运行时清零对象区）**，
> 是运行期全局槽位，不是字符串。真正的字符串在 rec1 只读数据段，引用链见 §3。

---

## 0. 结论速览（两个 entry 的差异）

| 维度 | CC效果 `color_chrome_effect_entry` | FX蓝 `color_chrome_fx_blue_entry` |
|---|---|---|
| 设置键（key） | `"color_chrome_effect"`（file 0x32D44 → 0x02F856F4） | `"color_chrome_fx_blue"`（file 0x32D58 → 0x02F85708） |
| 设置表序号 | index **2** | index **3**（紧邻，同一组） |
| 分组 | group **1**（与 FX蓝同组） | group **1** |
| 值域/类型 | `0x00020000`（3 档枚举） | `0x00020000`（完全相同） |
| 选项标签 | `OFF / WEAK / STRONG`（共用同一数组 file 0x34CE0） | **共用同一数组**（不是各自一份） |
| 选项值 | `"off"/"weak"/"strong"`（共用 file 0x34D0C） | **共用** |
| 选项键 | `"effect"`（file 0x34CEC） | **共用** |
| UI 长标签 | `"COLOR CHROME EFFECT"`（0x02F859FC） | `"COLOR CHROME FX BLUE"`（0x02F85A18） |
| UI 短标签 | `"CHROME"`（0x02F85A10） | `"FX BLUE"`（0x02F85A30） |
| 组标签 | `"COLOR CHROME"`（0x02F855C4，file 0x2CE28） | 同组，引用同一个 |
| entry 名字符串 | `"color_chrome_effect_entry"`（0x02F859E0，只在本项描述符出现 1 次） | `"color_chrome_fx_blue_entry"`（0x02F859C4，同样只出现 1 次） |
| 回调对 | `0x28C30` / `0x28E58`（file） | `0x28C40` / `0x28EC4`（file） |
| 参数记录链 | `0x34D74`（首项 id `0xFF000AA6`） | `0x34D68`（首项 id `0xFF000AA9`） |
| 运行期状态槽 | 独立（见 §4：`0x02FA9524` 计数 + `0x02FA952C`） | 独立（`0x02FA9530` 计数 + `0x02FA953C` 16 槽表） |

**一句话**：两者是"同一分组（group 1）、同一枚举类型、同一组选项（OFF/WEAK/STRONG）、同一 `effect` 键"
下的两个并列设置项，差异仅在：名字/id、两处 UI 标签、两条独立回调链、两套独立运行期槽位。
也就是说，FX蓝 在结构上不是新类型，而是 CC效果 的同构兄弟项——这既是移植能复用 CC效果 挂点的依据，
也是它在 50R 上"只差一个描述符注册 + 一条参数应用链"的原因。

---

## 1. 静态设置表（rec1 只读数据段，`runtime = file + 0x2F529B0`）

### 1.1 分组表：file 0x33ADC 起，12 字节/项 `{key, label, flags}`

| key | label | flags | 解释 |
|---|---|---|---|
| `"grain_effect"` | `"GRAIN EFFECT"` | `0x200` | 首项 index=0，项数=2 |
| **`"color_chrome"`** | **`"COLOR CHROME"`** | **`0x202`** | **首项 index=2，项数=2** |
| `"halation"` | `"HALATION"` | `0x304` | |
| `"clarity"` | `"CLARITY"` | `0x107` | |
| `"smooth_skin"` | `"SMOOTH SKIN EFFECT"` | `0x108` | |
| `"light_leaks"` | `"LIGHT LEAKS"` | `0x309` | |
| `"d_range_priority"` | `"D RANGE PRIORITY"` | `0x10C` | |
| `"film_borders"` | `"FILM BORDERS"` | `0x1020D` | |
| `"negative"` | `"NEGATIVE"` | `0x1010F` | |
| `"date_stamp"` | `"DATE STAMP"` | `0x10410` | |
| `"photometry"` | `"PHOTOMETRY"` | `0x114` | |
| `"mist"` | `"MIST FILTER"` | `0x215` | |

flags 拆解：`低字节 = 本组首项在设置表中的下标`，`高字节 = 本组项数`（0x100 位为"扩展组"标记）。
`color_chrome` 组 = index 2 起 2 项 → 正好是 `color_chrome_effect`(2) + `color_chrome_fx_blue`(3)。

### 1.2 设置表：file 0x33B6C 起，16 字节/项 `{name, type, id}`

`id` 小端四字节为 `[00][group][00][index]`（本文件样本：byte2=分组号，byte3=顺序号）。

| index | name | type | id | 分组 |
|---|---|---|---|---|
| 0 | `"grain_roughness"` | 0x00020000 | `0x00000000` | 0 |
| 1 | `"grain_size"` | 0x00020000 | `0x01000000` | 0 |
| **2** | **`"color_chrome_effect"`** | **0x00020000** | **`0x02010000`** | **1** |
| **3** | **`"color_chrome_fx_blue"`** | **0x00020000** | **`0x03010000`** | **1** |
| 4 | `"halation_strength"` | 0x00040000 | `0x04020000` | 2 |
| 5 | `"halation_color"` | 0x00020000 | `0x05020000` | 2 |
| 6 | `"halation_size"` | 0x00020000 | `0x06020000` | 2 |
| 7 | `"clarity"` | 0x00050000 | `0x07030000` | 3 |
| 8 | `"smooth_skin"` | 0x00020000 | `0x08040000` | 4 |
| 9 | `"light_leaks"` | 0x00020000 | `0x09050000` | 5 |
| 10 | `"light_leaks_color"` | 0x00020000 | `0x0A050000` | 5 |
| 11 | `"light_leaks_expired"` | 0x00010000 | `0x0B050000` | 5 |
| 12 | `"d_range_priority"` | 0x00030000 | `0x0C060000` | 6 |
| 13 | `"film_borders"` | 0x00010000 | `0x0D070000` | 7 |
| 14 | `"film_borders_style"` | 0x00040000 | `0x0E070000` | 7 |
| 15 | `"negative"` | 0x00010000 | `0x0F080000` | 8 |
| 16 | `"date_stamp"` | 0x00010000 | `0x10090000` | 9 |
| 17 | `"date_stamp_style"` | 0x00020000 | `0x11090000` | 9 |
| 18 | `"date_stamp_format"` | 0x00030000 | `0x12090000` | 9 |
| 19 | `"date_stamp_corner"` | 0x00010000 | `0x13090000` | 9 |
| 20 | `"photometry"` | 0x00050000 | `0x140A0000` | 10 |
| 21 | `"mist.type"` | 0x00020000 | `0x150B0000` | 11 |
| 22 | `"mist.grade"` | 0x00040000 | `0x160B0000` | 11 |

→ **CC效果 与 FX蓝 唯一的表内差异 = name 字符串 + 序号 2 / 3；type 和 group 完全一致。**

### 1.3 UI 描述符（file 0x34CA0 / 0x34CB4，20 字节/项）

```
0x34CA0  "COLOR CHROME EFFECT"   (0x02F859FC)
0x34CA4  "CHROME"                (0x02F85A10)
0x34CA8  0x02F87690 -> file 0x34CE0  ["OFF","WEAK","STRONG"]
0x34CAC  0
0x34CB0  0

0x34CB4  "COLOR CHROME FX BLUE"  (0x02F85A18)
0x34CB8  "FX BLUE"               (0x02F85A30)
0x34CBC  0x02F87690 -> file 0x34CE0  ← 同一个选项数组
0x34CC0  0
0x34CC4  0
```
紧随其后（0x34CC8 起）是共用/挂接信息：
```
0x34CC8  0x64
0x34CD0  0
0x34CD4  0x000104EC          ; 参数/通道标记
0x34CD8  -> code file 0x28BAC ; 回调（与 0x2CE18 里 0xE59FD008+bl 的那段桩同源）
0x34CDC  -> file 0x34D18      ; 参数记录链
0x34CE0  "OFF" / "WEAK" / "STRONG"          (0x02F85A5C/60/68)
0x34CEC  "effect"                            (0x02F85A80)
0x34CF0  -> file 0x34D0C  ["off","weak","strong"]  n=3
0x34CFC  -> file 0x32D68  ("blue"，"color_chrome_fx_blue" 的子串)
```

### 1.4 entry 名与标签字符串（file → runtime）

```
0x33004 "CHROME FX BLUE"              0x02F859B4
0x33014 "color_chrome_fx_blue_entry"  0x02F859C4
0x33030 "color_chrome_effect_entry"   0x02F859E0
0x3304C "COLOR CHROME EFFECT"         0x02F859FC
0x33060 "CHROME"                      0x02F85A10
0x33068 "COLOR CHROME FX BLUE"        0x02F85A18
0x33080 "FX BLUE"                     0x02F85A30
0x33088 "fm_enroll_color_chrome_still_pass"  0x02F85A38   ← 见 §5
0x330AC "OFF" 0x330B0 "WEAK" 0x330B8 "STRONG"
0x330C0 "color-chrome" 0x330D0 "effect" 0x330D8 "off" 0x330DC "weak" 0x330E0 "strong"
```

### 1.5 entry 名字符串的静态引用点（全包各 1 处）

| 字符串 | 持有地址(file) | 所在结构 |
|---|---|---|
| `"color_chrome_fx_blue_entry"` | 0x2CED0 | 描述符块 `0x2CEB8..0x2CF10` |
| `"color_chrome_effect_entry"` | 0x2CE74 | 描述符块 `0x2CE60..0x2CEB8` |
| `"CHROME FX BLUE"` | 0x2CE84 | 与 effect_entry 同一块 |
| `"COLOR CHROME"` | 0x2CE28 | 组描述符 `0x2CE24` 起 |

两块结构逐字段对齐（各 0x5C 字节间隔，0x2CE74 → 0x2CED0）：

```
0x2CE24  [ctx=0x02FB0FE8] "COLOR CHROME" 3 [opts 0x34CE0] 0 [fn 0x28C30] [fn 0x28E58] 2 [0x34D74] 0 0 0xCD
0x2CE74  "color_chrome_effect_entry" 0 0 0 "CHROME FX BLUE" 3 [opts 0x34CE0] 0 [fn 0x28C40] [fn 0x28EC4] 2 [0x34D68] 0 0 0xCD
0x2CED0  "color_chrome_fx_blue_entry" 0 0 0
         0x02F925B8 → file 0x37D3C ("color-chrome" 记录头)
         0x02F91750 → file 0x377A4
         0x02F92118 → file 0x37BCC
         0x02F92270 → file 0x37D24
         fn 0x2923C / 0 / 0x1A4 / "HIDE FEATURES"
```

注意 0x2CEF0 起的 `0x2F925B8`、`0x2F91750`、`0x2F92118`、`0x02F92270` 都是 **payload 内的记录指针**
（file 0x37D3C / 0x377A4 / 0x37BCC / 0x37D24），这些记录自身形如
`{name_ptr, key_ptr, fn1, fn2, state_ptr, size, "GVFF"…}` —— 即"feature 记录链"，FX蓝 的那条链
和 CC效果 的那条链内容不同（记录头分别指向 `"color-chrome"` 与另一组键）。

---

## 2. 运行期对象区（rec26 BSS）里的槽位布局

`0x02FA9220..0x02FA9540` 这一带是 XPP 模块运行期全局槽（ffboot 清零后由模块初始化填充）。
在 0x1BA9C..0x1C2E4 一段代码里出现的槽位：

| 槽地址 | 代码里怎么用 | 角色（推断） |
|---|---|---|
| 0x02FA9220 | `ldr r2,=0x02FA9220; ldr r3,[r2]; orr r3,r3,#1/#2; str r3,[r2]`（8 个函数里共 20 处）| `color_chrome_fx_blue` 的位标记字 |
| 0x02FA9224 | 0x1BA10 里读取 | 同上对象内字段 |
| 0x02FA9428 / 0x02FA9440 | 0x1BA10 里读取（`ldr r0,=…; blx r2` 的 r2 是取数函数）| 查询用指针/表 |
| 0x02FA9458 / 0x02FA945C / 0x02FA949C | 0x1BE9C 里作为表 | 表 |
| **0x02FA94DC** | `ldr r3,[r1,#0xC]; add 1; str`（0x1BAB8、0x1BE9C）| **entry 对象**【+0xC 计数】 |
| 0x02FA94EC/F0/F4/F8/FC | 0x1BE9C / 0x1BAB8 里读写 | entry 对象字段（F8 作"待处理标志"，读后清 0）|
| 0x02FA9500 | `ldrsh` 查表（0x1BB40）| 16 项有符号表 |
| 0x02FA9504/08/0C/10/14 | 0x1BB40 / 0x1BE9C 读写 | 槽位表 / 索引 |
| **0x02FA9524** | 0x1BC50、0x1BDD0 里递增 | **槽位 A 计数** |
| **0x02FA952C** | 0x1BC50 使用 | **槽位 A 数据** |
| **0x02FA9530** | 0x1BCBC、0x1BDD0、0x1BE9C 里递增 | **槽位 B 计数** |
| **0x02FA953C** | 0x1BCBC `ldrex/strex` 16×12B 表、0x1BE9C 查表 | **槽位 B 表（16 槽 × 12 B）** |

两组槽位互为对称结构（都带一个计数 + 一个数据/表），对应两个 entry：

```
槽位 A : 0x02FA9524 (count) + 0x02FA952C
槽位 B : 0x02FA9530 (count) + 0x02FA953C (16 × 12 B, 用 ldrex/strex 做原子占位)
```

## 3. 0x1BA9C..0x1C2E4 函数群逐个说明（file 偏移；runtime = +0x02ED87E8）

| file | runtime | 作用（静态还原） |
|---|---|---|
| 0x1BA0C 前 | — | 常量池 |
| **0x1BA10** | 0x02EF41F8 | 小查询函数：`if (r0 > 7) return;` 用 0x02FA9440 / 0x02FA9428（取数函数 `*0x02EF3EC4`）比对字段，命中则到 0x02FA9224 置位；否则调用 0x02F91750 对象上的两个内部函数（file 0x18F?? 取回 0x02EE8920/0x02EE8898 的函数指针）。**"当前 entry 是否生效/显示"的谓词** |
| **0x1BAB8** | 0x02EF42A0 | `if (*(u32*)0x02FA94F8) { (*(u32*)0x02FA94DC + 0xC)++; } *(u32*)0x02FA94F8 = 0;` → **提交计数**（把"待提交"标志转成 entry 对象的 +0xC 计数，然后清标志）|
| **0x1BAE8** | 0x02EF42D0 | 变参包装器：`bl 0x1BE9C`（栈上 4 个参数 + 对齐）|
| **0x1BB20 / 0x1BB30** | 0x02EF4308 / 0x02EF4318 | 两个 3 指令 veneer（push; add fp; ldr pc,[pc,#-4]），后随占位字 0x0153B820（运行期由补丁/重定位写入），**内部调用跳板** |
| **0x1BB40** | 0x02EF4328 | 初始化/扫描 16 槽表：读 0x02FA950C/0x02FA9510/0x02FA94FC/0x02FA9500(有符号表)/0x02FA9514，`mov r0,#0x6100; mvn r1,#0xF000000F` 组成 8 字节键调用 `0xD04888`（系统 API 桩），成功后 `++*(u32*)0x02FA94DC` |
| **0x1BC50** | 0x02EF4438 | **槽位 A**：读 0x02FA952C，调 0x02EF1764（file 0x19F7C）与两个外部桩；操作 0x02FA9524 |
| **0x1BCBC** | 0x02EF44A4 | **槽位 B 分配器**：`dmb; ldrex/strex` 在 0x02FA953C 的 16×12B 表中找空槽（状态 0→2），槽内写 `{state=2, count(+1), handle}` 再写 0x6100 键调 0xD04888；失败返回 -0x10/-4/-0x15 等；成功 `++*(u32*)0x02FA9530` |
| **0x1BDD0** | 0x02EF4504 | 槽位 B 释放/清理：调桩，空槽状态回写，`0x02FA9524` 计数参与 |
| **0x1BE50** | 0x02EF4584 | 状态更新：写 0x02FA952C?/0x02FA94…（参数登记），调用两个桩后清零 |
| **0x1BE9C** | 0x02EF4684 | **大解析函数（xpp_assignments 主循环）**：遍历 `xpp_assignments` 表（字符串 file 0x32F98 "xpp_assignments" → 0x02F85A48），按 id 分发到 0x02FA9458/0x02FA949C/0x02FA94DC/0x02FA94F8/0x02FA94FC/0x02FA9500/0x02FA9504/0x02FA9508/0x02FA950C/0x02FA9510/0x02FA9514/0x02FA9530/0x02FA953C；分支里判 `0x6100` 魔数（"已占位"句柄）并做 `(r1 & 0xf)*12` 定位 0x02FA953C 槽项、`ubfx r0,r0,#4,#0x18` 取 handle 比对 → **这是把 assignment 绑定到 16 槽表的代码** |
| 0x1C24C.. | 0x02EF4A34 | 尾部分支：对 `0x02FA94F8` 再做一次计数回写 |

> 说明：0x1BB20/0x1BB30 的 `ldr pc,[pc,#-4]` 占位字（0x0153B820）不在镜像内，
> 属于运行时才回填的跳板；0x1BCBC/0x1BB40 调用的 `0xD04888`、0x1BC50 的
> `0x02314574`/`0x0162BDAC` 都是镜像外的系统/服务桩，不在 FM_XPP 里。

## 4. 两个 entry 的差异（结构化）

| 项 | CC效果 | FX蓝 |
|---|---|---|
| 设置键 | `color_chrome_effect` (0x02F856F4) | `color_chrome_fx_blue` (0x02F85708) |
| 设置表项 | index 2 / group 1 / type 0x20000 | index 3 / group 1 / type 0x20000 |
| 组 | `color_chrome`（`"COLOR CHROME"`），组内 2 项 | 同组 |
| 选项 | OFF/WEAK/STRONG（file 0x34CE0），值 off/weak/strong（0x34D0C），key `effect` | 完全共用 |
| UI 标签 | `COLOR CHROME EFFECT` / `CHROME` | `COLOR CHROME FX BLUE` / `FX BLUE` |
| entry 名 | `color_chrome_effect_entry`（file 0x2CE74 描述符） | `color_chrome_fx_blue_entry`（file 0x2CED0 描述符） |
| 描述符内回调 | fn(file 0x28C30) + fn(file 0x28E58) | fn(file 0x28C40) + fn(file 0x28EC4) |
| 参数记录链 | file 0x34D74（首项 0xFF000AA6，后接 0x02F83FDC… 记录指针） | file 0x34D68（首项 0xFF000AA9，后接 0x02F83FDC… 同一批记录指针） |
| 运行期槽 | 0x02FA9524 / 0x02FA952C（fn 0x1BC50 操作）| 0x02FA9530 / 0x02FA953C（fn 0x1BCBC 的 16 槽表）|
| "待提交"标志 | 共用 0x02FA94F8 → 0x02FA94DC+0xC | 同 |
| 位标记 | 共用 0x02FA9220 字 | 同 |

> 归属提示：上表"运行期槽"一列的 A/B 对应尚未 100% 证实（哪一组挂 FX蓝）。
> 判定方法：跟踪模块初始化时由 0x2CE74 / 0x2CED0 两个描述符写入 0x02FA9524 / 0x02FA9530 顺序，
> 或对照 0x1BE9C 里对 0x02FA9530 的赋值处；本次因篇幅未做动态验证，先按"B=FX蓝"（因为 0x02FA953C
> 的 16 槽表只在 0x1BCBC/0x1BE9C 出现，而 0x1BE9C 的 assignment 分支显式判 0x6100 句柄）标注。

## 5. still-pass 钩子（顺带解决）

`"fm_enroll_color_chrome_still_pass"`（file 0x33088 → 0x02F85A38）唯一直引用在
**file 0x2D618**，位于 code 段末端的"命名模块注册表"（file 0x2D5B0 起，16 字节/项）：

```
{ fn_ptr, bss_ctx, name, flag }   // 例：0x2D610: {0x02F01484, 0x02FACA60, "fm_enroll_color_chrome_still_pass", 1}
```

全表（file 0x2D5B0..0x2D650）：

| file | fn (runtime) | ctx (BSS) | name | flag |
|---|---|---|---|---|
| 0x2D5B0 | 0x02EE5C14 | 0x02F95108 | `release` | 3 |
| 0x2D5C0 | 0x02EE8940 | 0x02F95118 | `background` | 3 |
| 0x2D5D0 | 0x02EFA708 | 0x02FA9954 | `control_boot` | 2 |
| 0x2D5E0 | 0x02EFB278 | 0x02FA9AD8 | `fm_features_start` | 2 |
| 0x2D5F0 | 0x02F05514 | 0x02FACFE4 | `enroll` | 2 |
| 0x2D600 | 0x02EFAFD0 | 0x02FA9ADC | `register_features` | 1 |
| **0x2D610** | **0x02F01484** (file 0x28C9C) | **0x02FACA60** | **`fm_enroll_color_chrome_still_pass`** | **1** |
| 0x2D620 | 0x02F04650 | 0x02FACE50 | `register_encoder_callback` | 1 |
| 0x2D630 | 0x02F051C8 | 0x02FACEA8 | `enroll` | 1 |
| 0x2D640 | 0x02EFD7E8 | 0x02FAA100 | `features_changed` | 0 |

- still-pass 处理体 = **file 0x28C9C**（runtime 0x02F01484），上下文 0x02FACA60；
- 与 FX蓝 直接相关的回调在 file 0x28C40/0x28EC4（runtime 0x02F01428/0x02F016AC），
  和 still-pass 本体 (0x28C9C) 相邻 → 同一段"CC/FX蓝 参数落地"代码簇，
  移植时要盯的就是 file 0x28C30..0x28F00 这一簇（runtime 0x02F01418..0x02F016E8）。
- 这张表里 `flag` 推测是"启动阶段/优先级"（3 的 release/background 最先，0 的 features_changed 最后）。

## 6. 仍未完成 / 下一步

1. 确认 A/B 两组槽位与 FX蓝/CC效果 的对应（§4 末尾）。
2. 读 file 0x28C30..0x28F00 一簇（4 个函数），恢复 `effect ∈ {off, weak, strong}` 如何变成图像参数
   （"still pass" 改的到底是什么参数），这是移植到 50R 的实际落点。
3. 检查 50R 固件（GXUP0002.DAT）里 `color_chrome` 组 / `COLOR CHROME` 组表是否只含 1 项
   （即 CC效果），确认插入第 2 项（FX蓝）时哪些表需要扩容。
4. `xpp_assignments` 表（字符串 file 0x32F98 → 0x02F85A48）里两条 entry 的 assignment 列表差异。
