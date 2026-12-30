# FX蓝 / CC效果：OFF/WEAK/STRONG 到图像参数的完整链路

对象：`FM_XPP.BIN`（XE3 v1.32 的 `xe3b2_fmxpp.bin`，233,400 B）。
代码段基址 `runtime = file + 0x02ED87E8`（rec0，`0x02EE0000..0x02F05E38` → file `0x7818..0x2D650`）；
只读数据段 `runtime = file + 0x2F529B0`（rec1，`0x02F80000..0x02F89D7C` → file `0x2D650..0x373CC`）。

## 0. 一句话结论

设置项只是三个互斥档位 0/1/2（OFF/WEAK/STRONG），**不进 XPP 参数块本身**；
它先落在两个 BSS 字里（CC效果 `0x02FACAD8` / FX蓝 `0x02FACAD4`），
变更时只发一个"脏位"事件；真正把它变成图像参数的是两条路：

1. **still-pass 提交路径**：`0x28F64` 把当前 `(模式 arg0, cc, fx)` 三元组交给 `0x2EF9C20`，
   后者按 `[arg0][cc][fx]` 查一张**三元索引表**（6 个 `(enable,amount)` 对）和一张
   **二值索引表**（12 个 `s16` 系数），拼出 `0xE4` 字节的 XPP 参数块，再由 `0x2EF9420`
   校验后拷进 `ctx+0x10400`、置标志 `ctx+0x104E8`；
2. **变更通知**：`0x2EF55E4 → 0x2EF50C0` 原子置/清掩码位 `0x02F91894`，状态机
   `0x2EF52AC` 消费该掩码，最终回调 `0x2EF44A4`(file `0x1BCBC`) 生成 `0x6100` 消息
   投递给本镜像之外的 `0xD04888`。

`0x2FACAD8/0x2FACAD4` 本身只在描述符 getter/setter 里出现，没有别的消费者。

---

## 1. 四个函数（`file 0x28C30` 那一组）

| 函数(file) | 符号含义 | 行为 |
|---|---|---|
| `0x28C30` | `get_cc()` | `return *(u32*)0x02FACAD8` |
| `0x28C40` | `get_fx()` | `return *(u32*)0x02FACAD4` |
| `0x28E58` | `set_cc(val, ctx)` | `if(val>2) return; if(!gate(0x2F925B8,ctx)) return; set_if_changed(val, fx_current)` |
| `0x28EC4` | `set_fx(val, ctx)` | 同上，但 `set_if_changed(cc_current, val)` |

两种描述符的绑定（file `0x2CE00` 起，`0x3C` 字节/条）：

- CC效果 记录：`file 0x2CE28` 标签 `"COLOR CHROME"`、`+0x10` getter `0x2F01418`(=0x28C30)、
  `+0x14` setter `0x2F01640`(=0x28E58)、`+0x18` = `2`、选项元数据 `0x2F87724`、key `"color_chrome_effect_entry"`
- FX蓝 记录：`file 0x2CE84` 标签 `"CHROME FX BLUE"`、getter `0x2F01428`(=0x28C40)、
  setter `0x2F016AC`(=0x28EC4)、`+0x18` = `2`、选项元数据 `0x2F87718`、key `"color_chrome_fx_blue_entry"`

两条记录共用选项表 `0x02F87690`（即 `OFF/WEAK/STRONG` 三元表）和标志 `0xCD`。

**结论：`0x02FACAD8` = CC效果，`0x02FACAD4` = FX蓝。**（与 setter 里"改一个、保留另一个"的写法一致）

伪代码（`set_if_changed` = file `0x28D58`）：

```c
int set_if_changed(int a, int b) {          // 0x28D58, a=cc, b=fx
    if (a > 2 || b > 2) return 0;
    if (a == cc && b == fx) return 0;
    cc = a; fx = b;
    if (cb_2EF55E4) cb_2EF55E4((a | b) != 0);   // 只传"有没有开"
    return 1;
}
```

`0x28CB8` 是带校验的成对写入（`{a,b}` 结构 + `notify` 标志，参数非法时走 `0x2EE8898` 报错），
由文本解析 `0x28DD4`（`"color-chrome"` 设置项解析器，最多 5 个 token → 两个数 → `0x28D58`）调用；
`0x28C9C`/`0x28BAC`/`0x28C50` 是 still-pass 注册与快照（见 §4）。

`0x2EE8920(0x2F925B8, ctx)` 是前置门：`return (0x2EE88B4(...) == 1)`，即"该 entry 当前允许改"，
两个 setter 都先过这道门，不满足就静默返回。

---

## 2. BSS 槽位（rec26 区，`0x02F925D0..0x02FF1E64`）

| 地址 | 含义 |
|---|---|
| `0x02FACAD8` | CC效果档位 0/1/2 |
| `0x02FACAD4` | FX蓝档位 0/1/2 |
| `0x02FACAAC` | still-pass 上下文句柄（0=未激活） |
| `0x02FACAB0/B4/B8` | still-pass 状态：提交结果 / 进行中标志 / **打包参数** |
| `0x02FACAA4/A8/CC` | still-pass 计数（空上下文次数）、空上下文计数、阶段号 |
| `0x02FACAC0..D0` | still-pass 回执统计 |
| `0x02F91894` | 通知掩码位（bit0 = color chrome 变更） |
| `0x02F91890` | 掩码待处理标志（0/1，原子比较交换） |
| `0x02FA9530/3C` | 0x6100 消息的槽位表（16×12B，原子 CAS）与序号 |

---

## 3. 变更通知链

```
set_cc/set_fx (0x28E58/0x28EC4)
   └─ set_if_changed (0x28D58)  ──写 0x2FACAD8 / 0x2FACAD4
        └─ 0x2EF55E4(enabled)     mov r1,r0; r0=1; bl 0x2EF50C0
             └─ 0x2EF50C0(bit=1, enabled)
                  · atomic: 0x2F91894 |= 1   (enabled≠0)  / &= ~1 (enabled==0)
                  · atomic: 0x2F91890 = 1
                  · 0→1 跳变时回调 0x2EF44A4(0x2EF53B0)
                  · 若 enabled≠0 再调 0x2EF4FF4(...) 取返回码
```

- `0x2EF50C0` 的调用者还有 `0x2EF52AC`（状态机，`mask` 与期望值比较后发回调/清标志）、
  `0x2EF5618` 等，都在同一个"变更派发"模块里（file `0x1C8D8` 附近）。
- **0x2EF44A4 = file `0x1BCBC`**（上一版把它当成"FX蓝 entry 注册"，实际是派发回调）：
  在 `0x02FA953C` 的 16 项 × 12B 表里原子占一个空槽（`state: 0→1→2`），
  槽内容 `{state, seq=++counter, arg=ctx}`，然后
  `msg = {0x6100, idx | (seq<<4), 0}` 调 `[0xD04888](&msg)`；
  成功则 `0x02FA9530++`、清槽。`0xD04888` 在 FM_XPP 之外（主固件 RAM 地址），
  是交给 XPP 驱动的命令入口，消息号 **`0x6100`**。
- `0x2EF53B0` 是这条路径上的内部状态对象（`0x2EF53B0` 起被 `0x2EF44A4` 当参数用）。

所以"档位变化"对外只表现为：**掩码位 0x02F91894 bit0 置位 + 一条 0x6100 命令**，不是直接把数值写进 XPP 参数区。

---

## 4. still-pass 提交路径（数值真正变成图像参数的地方）

### 4.1 注册与激活

- 模块描述符 `0x02F87678`（file `0x34CC8`）：`{0x64, 0, 0, 0x104EC, fn=0x28BAC, 0x2F876C8, …}`
  → 由 `0x28C9C` 调 `0x2EF6EA8` 注册（`0x28C9C` 就是 `"fm_enroll_color_chrome_still_pass"` 的模块入口）。
- `0x28BAC(ctx)`：`ctx!=0` 时存 `0x2FACAAC=ctx`、清 `B0/B4/B8`；`ctx==0` 时累加 `0x2FACAA4` 并清空。
- `0x28C50(r0)`：把 `{cc, fx}` 两个数连同描述符 `0x2F8769C`（file `0x34CEC`）交给 `0x2EE5958`（成对发布）。
- `0x28F30(u32*out)`（file `0x28F30`，VA `0x2F01718`）：写 `out = {0, cc, fx, 0}`，返回 `(cc|fx)!=0`。
  外层包装 `0x29208` 写固定 BSS `0x2FACADC`。

### 4.2 提交函数 `0x28F64(req)`（file `0x28F64`，VA `0x2F0174C`）

`req = {arg0, cc, fx, …}`，`cc/fx ∈ 0..2`，`arg0 ∈ 0..3`：

```
0x2FACACC = 5                         ; 阶段
if (!0x2FACAAC) { 0x2FACAA8++; return 0; }
if (cc>2 || fx>2) { 0x2FACAB4=0; return 0x2FACAB0!=0; }
0x2FACAB8 = 0
if (0x2EF9C20(arg0, 0, cc, fx, &buf) != 1) fail      ; 建参数块
if (0x2EF9420(&buf, ctx)      != 0) fail             ; 校验+拷入 ctx+0x10400
0x2FACAB8 = 0x10000 | (fx<<8) | (cc<<4) | arg0       ; 打包字
0x2FACACC = 0; 0x2FACAB0 = 1; 0x2FACAB4 = 0; return 1
```

打包字 `0x02FACAB8`：`bit16=有效`，`[4:7]=cc`，`[8:11]=fx`，`[0:3]=arg0`。
**注意：在 FM_XPP 里没有找到读这个字的指令**（movw/movt 直接寻址扫描与全文件 dword 指针扫描均为 0 命中），
更像只写留痕/诊断，而非参数通道。

`0x290F8(resp)`（file `0x290F8`）是回执回调：`resp->ctx` 里取 `{cc,fx}` 打包进 `0x2FACAC0`、累加统计，
再调 `0x28F64(ctx)`；`0x290D8` 在 `resp->active` 时调 `0x28A8`（清 `0x2FACAB0`）。
这两个与 `0x28F64` 的地址只出现在 still-pass 模块表 `0x34D10..0x34D50` 里（`0x34D44→0x2F018E0`）。

### 4.3 参数块生成 `0x2EF9C20(arg0, cfg, cc, fx, out)`（file `0x21438`）

校验：`cc>2 || fx>2 || arg0>3` → 返回 `-0x15`；`arg0∉{0,3}` 且 `cc=fx=0` → 返回 0（空）。

```
out[0x00..0x14] (6×u32)  = 固定表 0x2F860CC 的 6 个 u16 原值
out[0x18..0x2c] (6×u32)  = 三元表[arg0][cc][fx] 的 bit0        (enable)
out[0x30..0x44] (6×u32)  = 三元表[arg0][cc][fx] 的 >>1        (amount)
out[0x48],[0x4c]         = arg0∈{0,1} ? (cfg[0], cfg[1]) : (0,0)   ; cfg 默认 0x2F860C4 = (0x1D9F, 0x4C06)
out[0x50..0x7c] (12×u32) = 二值表[arg0][cc≠0][fx≠0] 的 12 个 s16
out[0x80]                = (arg0∈{2,3}) ? 1 : 0
out[0x84..0xf3]          = 固定模板 0x2F86064.. 逐字拷贝 (0x70 字节)
```

**表 1：三元表 `0x2F86258`（file `0x338A8`）**，索引 `arg0*0x6C + cc*0x24 + fx*0x0C`，
每项 6 个 `u16`，编码 **`u16 = (amount<<1) | enable`**（`amount` 与模板里的 `160/250/128` 同量纲）：

| arg0 | 说明（观测到的形状） |
|---|---|
| 0 | 纯加法：`cc=1`→ 全 256；`cc=2`→ 全 512；`fx=1`→ slot0=160、slot4/5=256 且 enable；`fx=2`→ slot0=320、slot4/5=512 |
| 1 | 基线 `[192,192,64,192,192,192]`；`cc` 抬 slot0..3（+160，slot2 64→288），封顶 512；`fx` 抬 slot4/5（每档 +160），封顶 512 |
| 2 | 基线 `[192,192,192,192,64,192]`，enable 位在 slot1/2；`cc` 抬 slot0,3,4,5（192→352→512，slot4 64→288→512）；`fx` 抬 slot1/2（192→352→512） |
| 3 | 基线全 0；`cc` 全 6 项 256/512；`fx` 仅 slot0/1/2 非零（160,256,256 / 320,512,512），enable 在 slot0/1/2 |

例（`arg0=0, cc=1(weak), fx=1(weak)`）：`raw = [0x200,0x200,0x200,0x200,0x201,0x201]`
→ enable `[0,0,0,0,1,1]`、amount `[256,256,256,256,256,256]`。
`cc=2(strong),fx=2(strong)` → 全 512、enable 仅 slot4/5。

**表 2：二值表 `0x2F860D6+2 = 0x2F860D8`（file `0x33728`）**，
索引 `arg0*0x60 + (cc>0)*0x30 + (fx>0)*0x18`，每项 12 个 `s16`：

| arg0 | `cc>0` 贡献 (slot 0..3) | `fx>0` 贡献 (slot 4,5) | 备注 |
|---|---|---|---|
| 0 | `368, 176, -720, 528` | `600, -233` | 基线全 0 |
| 1 | — | — | 4 个组合完全一样 = `367,176,-720,528,600,-233`（弱/强在此被抹平）|
| 2 | — | — | 4 个组合完全一样 = `176,367,233,0,600,-600,0,0,-720,0,0,528` |
| 3 | slot0,1,8,11 = `176,368,-720,528` | slot2,4,5 = `233,600,-600` | 纯加法 |

（`arg0=1/2` 时该表对 `cc/fx` 不敏感，档位差异只剩表 1 的 amount 与 §3 的通知。）

**固定模板 `0x2F86064`（file `0x336B4`）** 的 s16 视图：
`17, 160, 250, 0, 0, -229, 0, 0, 128, 143, 0, 0, …`（0x70 字节，`out+0x84..0xF3`）。
**固定表 `0x2F860CC`（file `0x3371C`）**：`0x0BC0, 0x14C0, 0x2700, 0x3080, 0x4780, 0x56C0`
（= 1504/2656/4992/6208/9152/11104 的 2 倍编码，原值写入 `out+0x00..0x14`）。

### 4.4 落盘 `0x2EF9420(buf, ctx)`（file `0x20C38`）

校验 `buf`：`[0x48],[0x4c] < 0x100000`；`[0x80] <= 1`；`[0x4c..0x7c]` 12 个值都在 `[-0x7FF, 0x7FF]`；
`[0x50..0x7c]` 6 对满足 `< 0x5A00`、`enable<=1`、`amount<=0x400`、严格递增。
通过则 `memcpy(ctx+0x10400, buf, 0xE4)`（`0x2EE58` 的 memcpy），
按 6 个 enable 位算 `ctx+0x10000+0x4E8`，清 `ctx+0x10000+0x4E4`。

---

## 5. 链路全图

```
用户改设置（OFF=0 / WEAK=1 / STRONG=2）
   │
   ├─ 描述符 getter/setter（CC:0x28C30+0x28E58 / FX:0x28C40+0x28EC4）
   │      └─ BSS 0x02FACAD8(cc) / 0x02FACAD4(fx)
   │
   ├─ set_if_changed 0x28D58 ──▶ 0x2EF55E4(enabled)
   │        └─ 0x2EF50C0(1,enabled) ──▶ mask 0x02F91894 bit0 + flag 0x02F91890
   │               └─(0→1) 0x2EF44A4(0x2EF53B0) ──▶ msg{0x6100,…} → [0xD04888]
   │
   └─ still-pass 提交 0x28F64{arg0,cc,fx}
            ├─ 0x2EF9C20：三元表(enable/amount×6) + 二值表(s16×12) + 模板
            ├─ 0x2EF9420：校验 → 0xE4 字节拷到 ctx+0x10400，置 flag +0x104E8
            └─ 0x2FACAB8 = 0x10000|(fx<<8)|(cc<<4)|arg0（本镜像内无人读）
```

## 6. 待确认 / 边界

1. `0xD04888` 是 FM_XPP 之外的固定地址（主固件 RAM/XPP 驱动入口）。要用 XE3 主固件确认
   `0x6100` 消息的消费者；GFX 50R 若要移植这段，对应函数地址不同。
2. `0x2EF9C20` 的 `arg0` 语义未定（0..3）。`arg0∈{2,3}` 时 `out+0x80=1` 且 `out+0x48/4c` 清零；
   `arg0∈{0,1}` 时 `out+0x80=0` 且 `out+0x48/4c` 取配置指针 `r1`（默认表 `0x2F860C4` 的 `0x1D9F,0x4C06`）。
   四个取值正好对应 4 组模板，可能是"胶片模拟大类/色彩模式"分组。
3. `arg0=1/2` 时二值表对 `cc/fx` 完全不敏感（4 个组合逐字节相同），档位差异只由表 1 的
   amount 承担；重写这段移植逻辑时不能按"表 2 会随档位变"来假设。
4. 打包字 `0x2FACAB8` 在 FM_XPP 内只写不读，仅作留痕这一结论基于静态扫描（直接寻址 + dword 指针），
   未做动态核对。

## 7. 复现

```
cd D:/Aiwork && python xfer/annot3.py 0x28C30 0x29700     # 4 函数 + 周边（file 偏移）
python xfer/refs2.py 0x2FACAD8 0x2FACAD4 0x2F91894 ...    # 地址/调用点扫描
```
脚本：`scripts/annot3.py`（正确映射的带注释反汇编）、`scripts/refs2.py`（movw/movt 与 BL 目标扫描）、`scripts/tbl.py`（数据表解析）。
