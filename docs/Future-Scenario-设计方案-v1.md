# Future Scenario · 最终设计方案 v1.0

> 2026-07-26 定稿 · Howard 方案 + 大管家方案合并
> 本文是 Future Scenario 的实现依据。数值以 `系数依据表-v0.md`（圣经）为准，本文与圣经冲突时以圣经为准。
> 流程：**了解规则 → Year 1 → Year 2 → Year 3 → Year 4 → Year 5 → 最终报告**

---

## 0. 一句话定位

Future Scenario **不预测真实城市的未来**，它让用户测试不同预算方案在明示假设下可能产生的结果。准确率不属于这个模式，属于 Historical Backtest。

---

## 1. 开始前的说明页

进入模拟前必须先讲清六件事（用户不点"我知道了"不能开始）：

1. 你管理的是**虚拟城市 Ashford**，不是 Scranton。
2. 模型参考 Scranton 公开数据与研究文献校准，每条规则都有出处或"简化假设"标注。
3. 第一年你有 **$18M = 18 coins**，**1 coin = 虚拟预算 $1M**。
4. 你要把预算分给六个部门，六个部门**共用一个钱包**。
5. 每年你要选一次外部环境，并抽一张随机事件（事件池开始前全部公示）。
6. 结果是教学情景，不是真实预测。

### 1.1 必须展示给用户的那本账 ⭐

这是本次改版的核心教学点，放在说明页最显眼处：

```
Ashford 全年预算                    $113M
  人员薪酬 · 健保 · 养老金 · 社保    −$73M   ← 你动不了
  利息与债务偿付                     −$11M   ← 你动不了
  刚性运营（水电 · 燃料 · 融雪盐等） −$11M   ← 你动不了
  ──────────────────────────────────────
  你能分配的                          $18M   =  18 coins
```

**"You control about 16% of the city budget."**

每一层的依据（页面上直接标注，详见 `scranton-2025-budget.md`）：

| 数字 | 依据 |
|---|---|
| 全年预算 $113M | ✅ **真实**：Scranton 2025 年预算总支出 **$113,170,111.88** |
| 人员成本 64% | ✅ **真实**：预算"账户总表"44010–44190 逐条加总 = **$72,783,648.04** |
| 利息与债务偿付 9.4% | ✅ **真实**：预算原行 "Interest and Debt Service (w/o TANS)" = **$10,629,020.93** |
| 刚性运营 $11M | ⚠️ **简化假设**：真实"其余运营"共 $29.76M，本模型假定其中约四成（水电、燃料、保险、融雪盐等）不可动 |

税收系数随之改为 **$14.9M/万人**（$113M ÷ 7.6 万人）。债务余额设为 **$140M**，按 8% 计息约 $11.2M，与真实债务偿付占比吻合（债务本金为简化假设，利息占比对齐真实）。

> **真实数据带来的两条硬约束**（必须写进假设说明）：
> ① 警察 $28.95M + 消防 $26.02M = 全市预算 **48.6%** —— 支持游戏中 Public Safety 权重 0.30 最高。
> ② Parks and Recreation 真实仅 **$2.0M**，约为警察的 **1/14**。游戏中六部门基准同为 3 枚是重大简化，**因此不使用 "maintenance level" 这个说法**——真实中各部门维持现状所需资金差异极大。

> 为什么钱包恰好是 18 枚：六个部门各 3 枚是"维持现状线"，3×6 = 18。开局你手上的钱**刚好够持平，一分不多**——想让任何一个部门变好，只能让另一个变差。这就是整个模拟的第一课。

---

## 2. 每年选择外部环境（五选一，逐年重选）

教授指出：不可能假设五年都是同一种情况。因此**每年重新选一次**。

> ⚠️ **系数已按"薄钱包放大效应"重新校准**：可支配预算只占收入的 16%，所以收入每变动 1%，对钱包的冲击是旧模型的约 **4.2 倍**。原定 ×0.96 会让一次 Slowdown 当场砍掉四分之一钱包。凡是走收入的系数一律缩小约 4 倍。这个放大效应本身是真实的（可支配越薄、城市越脆弱，正是 Act 47 城市的处境），但系数必须相应缩小才能玩。

| 环境 | 效果 |
|---|---|
| **Baseline** | 无修正 |
| **Slowdown** | 收入指数 **×0.99**、满意度 −1 |
| **Regional Growth** | 收入指数 **×1.01**、人口额外 +0.3% |
| **High Inflation** | 法定支出 **+1.5%**（复利，**永久留在账上**）——收入没少，能动的钱变少 |
| **Climate Stress** | 欠账额外 +$1M/年（养护成本上升）、洪水事件的灾难触发线降低 |

人口弹性**不变**（每偏离中性点 55 一分 ±0.2%，年变化 cap ±1.5%）——它是核心反馈循环，就该有力度。最终数值仍以策略穷举校准为准。

**三条规则**：

- **会累积**：收入指数逐年累乘且不回弹。连续两年 Slowdown = 0.96²，第三年选 Baseline 是"停在低位"，不是自动复原。Regional Growth 可以把坑填回来。High Inflation 对法定支出的抬升永久留在账上。
- **用户选的是"要测试的假设"，不代表市长能控制经济**。你的操作影响的是本地税基（教育复利、人口、满意度），不是区域经济。页面原话：*"You cannot fix the regional economy. You can only make your city stronger inside it."*
- **Climate Stress 与随机事件不冲突**：前者是长期环境（养护更贵、更脆弱），后者是当年天灾（具体的那场暴雨）。两者不重复计算伤害。

**防止躺赢**：不禁止用户五年全选 Regional Growth，但**终局报告必须完整披露假设路径**（例：`Baseline → Slowdown → Slowdown → Baseline → Growth`）。每个结果都绑定它的假设——这符合 "scenario, not forecast" 的立场。另提供两个预设路径按钮（"Recession then recovery" / "Sustained inflation"）方便快速开局。

---

## 3. 分配部门预算

- **Year 1 六个部门全部从 0 开始**，18 枚全部未分配。不替用户做决定。
- 页面提示语（定稿）：

  > **Every department starts at zero. The balanced reference plan is 3 coins per department, using all 18 coins.**

  **不使用 "maintenance level" 这个说法**——真实中各部门维持现状所需资金差异极大（Scranton 真实预算：警察 $28.9M vs 公园 $2.0M，相差 14 倍），说"维持线都是 3 枚"是不诚实的。3 枚只是**平衡参考点**，也是所有曲线的计算基准。
- **`18 coins remaining` 计数器必须显著**，实时更新。
- 提供 **Use balanced plan** 按钮：一键填成每部门 3 枚。是快捷方式，不是默认值。
- **18 枚未分完时，运行按钮不可用**（真实预算不会留白）。
- High Inflation 卡片上直接显示警告：**"Higher fixed costs carry into future years."**
- **Year 2–5 自动带入上一年的分配**，用户在此基础上调整；钱包变了的话自动等比适配并提示。
- 单部门上限 8 枚。
- **提交后不可悔棋**——和真实预算案一样，想改只能重开一局。

---

## 4. 下一年的钱包必须变化

18 枚只是 Year 1 的起点。往后每年由上一年的结果决定：

```
你的预算 → 服务分 → 满意度 → 人口 → 税基 → 收入 → 明年钱包
                                              ↑
                            债务利息 / 法定支出 从中扣除
```

- 税基与人口增长 → 明年钱多
- 人口流失 → 明年钱少
- 债务或利息上升 → 可支配被挤压
- 拿到拨款 → 当期临时增加

钱包范围 clamp 在 8–26 枚。**否则人口、税收、债务就只是展示数字，不会真正影响游戏。**

---

## 5. 部门之间如何关联（两层因果）

**第一层**：每个部门只改变自己的指标，**永不直接修改另一个部门**。

| 部门 | 首先改变什么 | 正式规则 |
|---|---|---|
| Public Safety | 应急响应与治安服务 | 砍 1 枚 −5 分 / 加 1 枚 +3 分（边际递减） |
| Transit | 公交覆盖与可靠性 | ≤1 枚客流崩溃 −12；正常区间 ±3/枚（阈值型） |
| Public Works | 道路状况与维修欠账 | 服务分 ±2/枚；**欠账 ∓$1M/枚**（欠账才是主线） |
| Parks & Rec | 公园使用与居民满意度 | 先向基准回退 30%（不维护就衰减）再吃当年投入 |
| Housing & Social | 住房稳定与社会服务 | **第 2 年（t+1）**才兑现 |
| Education | 教育结果与长期人才基础 | **第 3 年（t+2）**起兑现税基，**永久**；不进当年满意度 |

**教育正式规则（2026-07-26 定稿，已实现）**——把"项目覆盖的即时变化"与"教育成果的滞后变化"分开：

```
e = 当年教育 coins − 3 coins 基准

当年：
  教育服务分 += e × 1        代表项目覆盖、课程与学生支持能力
                             不进入居民满意度

Year 3（t+2）：
  教育服务分 += 两年前的 e × 2   代表滞后的学生支持与教育成果
  税基       += clamp(两年前的 e × 0.5%, ±1.5%)   永久

范例：投 4 枚 → 当年 +1，Year 3 再 +2，税基 +0.5%
     投 6 枚 → 当年 +3，Year 3 再 +6，税基封顶 +1.5%
     投 0 枚 → 当年 −3，Year 3 再 −6，税基封顶 −1.5%
```

要点：① **相对 3 枚基准**——正常投 3 枚不涨不跌，不会年年白涨；② 税基系数由 2% 降至 0.5%（薄钱包放大效应，见 §2），且**封顶在 6 枚处咬合**，超过 6 枚不再有额外税基收益，界面必须说明；③ **Year 3 先变的是教育本身，钱只是随后的、更弱的连带效果**。

**Year 3 年报措辞（定稿，按此顺序）**：

> Education funding from two years ago is now improving student support and education outcomes.
> A smaller citywide tax-base effect has also begun.

**绝不写**"教育投资正在永久提高税基"或"成年收入已经提高"。

**滞后期维持 t+2**（不改为 t+1）：五年窗口内 Year 3 已是对真实长期效应的大幅压缩，改成 Year 2 太快；且首页、方法论、README 与教授材料均已写明 "Year 3"。

⚠️ **但绝不可声称"文献证明教育投入第三年生效"**。NBER w20118 支持的是长期教育、工资与贫困结果的**方向**，并未给出三年这个滞后期。全站统一表述：

> **Education investment has delayed benefits. In this simplified five-year model, funding changes begin to affect results in Year 3. Research supports the long-term direction of the effect, not this exact timing.**

方法论面板底部免责声明同步改为：*Research supports this general pattern, not the exact coin numbers or this exact timing.*

**第二层**：六个部门的结果共同影响全市——

- 居民满意度 = 五部门加权（治安 0.30 / 工程 0.25 / 公园 0.20 / 公交 0.15 / 住房 0.10）。**教育被有意排除**：它当年不讨好，回报走税基通道。这是本项目最核心的教学张力。
- 满意度 → 人口（每偏离中性点 55 一分 ±0.2%，年变化 cap ±1.5%）
- 人口 → 税基 → 收入 → 债务 → **明年的共享预算**

所以不是"Police 加钱直接改变 Transit"，而是它们绕道城市整体产生间接联系。恶性循环与良性循环走的是**同一条管道**，方向由用户的选择决定。

---

## 6. 随机事件

### 6.1 三条铁律

1. **开始前全部公示**：说明页提供完整事件表（效果、触发条件、真实出处），一张不藏。
2. **用户每年自己抽**：分完预算、提交后点 **Draw This Year's Event**，不能挑结果。抽卡发生在**引擎外部**（浏览器），抽中的卡 ID 作为输入传给引擎——**引擎本身零随机，同输入同输出，可回测性不受破坏**。
3. **取材 Scranton 真实记录**，每张卡标注出处与真实金额。

**Scenario seed**：每局生成并显示一个 seed。相同 seed + 相同预算 + 相同外部环境 = 完全相同的结果，可复现、可分享、可用于测试。

**Historical Backtest 不抽卡**，直接加载当年真实发生的外部事件。

### 6.2 事件池（9 张，抽取不放回，一局最多抽 5 次）

**巨型财务事件一律改为条件事件**，否则输赢主要取决于运气——这正是教授担心随机性的地方。条件不满足时该卡不进入当年可抽池。

| 卡 | 进池条件 |
|---|---|
| Sell the Sewer System | 债务/收入比偏高时才出现——**困境城市才会卖资产**，Scranton 当年正是如此 |
| Credit Rating Upgrade | 债务、现金流与连续年度结果同时达标才触发 |
| Federal Rescue Funds (ARPA) | **不能作为普通随机奖励**：仅在严重衰退或公共危机情境下出现，且资金**限定用途**（不进通用钱包） |
| Back Pay Ruling | 保持外生（法律风险不看你表现），但**分三年支付** |
| 其余 | 无条件 |

**No Major Event 增至 3 张**（共 9 张）以降低波动。


因为城市已是真实体量（$114M 预算 / $150M 债务），事件可直接使用接近真实的金额。

| # | 卡 | 真实原型（已核实） | 游戏效果 |
|---|---|---|---|
| 1 | **Federal Rescue Funds** | Scranton 获 ARPA **$68.7M**；其中 $1.5M 拨给托幼与教育类社区补助 | **二选一**（体现"限定用途资金≠可支配"）：① 社区项目 → 满意度 +8，不留资产；② 基建+还债 → 欠账 −$15M、债务 −$40M |
| 2 | **Sell the Sewer System** | 2016 年以 **$195M** 售予宾州美国水务；市里预计净得 $95M，实际因地役权等成本降至 **$83M**；其中**逾 $40M 赎回高息债**、$22.9M 补养老金；2017 年 8 月 S&P 因此上调评级 | **二选一**：① 卖 → 债务 −$45M（利息立减，钱包变宽），但此后每年收入 −$2.5M（永久）、满意度 −4；② 不卖 → 无事发生 |
| 3 | **Back Pay Ruling** | 2011 年宾州最高法院判消防警察工会胜诉，$21M 判决；后续和解接近 **$30M** | **法律义务 $30M，未来 3 年每年支付 $10M**（计入当年法定支出），治安分 −5。**⚠️ 严禁双重计算**：不得同时"债务 +$30M"又"每年固定支出 +$10M"；只有当城市当年现金不足、必须举债支付时才增加债务 |
| 4 | **Flash Flood** ⭐ | 2023-09-09，90 分钟降雨 6 英寸，公私财产损失**逾 $10M** | **条件卡**：欠账 ≥$20M（Climate Stress 下降至 $15M）→ 内涝灾难：满意度 −8、工程分 −10、$10M 紧急抢修入债；否则 → "排水系统经受住考验"，满意度 −2。**同一张卡两种命运，差别全在你前几年** |
| 5 | **FEMA Mitigation Grant** | 洪灾后 FEMA BRIC 补助 **$2,717,213**，用于收购拆除 18 处受灾房产 | **二选一**：① 接受 → 自付 $1M 配套，欠账 −$3M；② 放弃 → 省钱，风险留着。刻意做得小——**补助有用，但填不平欠账** |
| 6 | **Pandemic Revenue Shock** | Scranton 2021 年疫情相关收入缺口约 **$4.4M**，占预算 3.8%，主要来自工资税 | **直接生效**：当年收入 ×0.962、满意度 −2；次年起自然恢复 |
| 7 | **Credit Rating Upgrade** | 2022-01 退出 Act 47 → 2023 年 S&P 十二年来首次升至投资级 **BB+ → BBB−**，2024 年再跳两级至 **BBB+** | **条件卡**：债务 < 1.2× 年收入才触发 → 利率 **8% → 6.5% 永久**。奖励财政纪律的正向"人祸考验" |
| 8 | **No Major Event** ×2 | —— | 无事发生。刻意放进牌堆：不是每年都有戏，抽卡才有真正的悬念 |

**设计原则"天灾考验人祸"**：随机决定是否发生，**伤害由用户过去几年的选择决定**（4 号与 7 号卡是范例）。

---

## 7. 每年运行后的结果页

每一年必须回答"数字为什么变"，分栏显示：

1. **这一年发生了什么**（外部环境 + 抽到的事件 + 事件走了哪个分支）
2. **城市指标如何变化**（人口、满意度、收入、债务、欠账）
3. **六个部门分别发生了什么**（服务分变化条）
4. **变化归因**——这是关键，三色分开：
   - 🟡 来自你的预算
   - 🔵 来自外部环境
   - 🔴 来自随机事件

### 7.1 归因怎么算：Shapley，不是简单差值

**简单做法是错的**：只跑"无事件 / Baseline 环境 / 只有预算"三个版本再取差值，三项之和**不等于**实际总变化——因为三个因素之间有交互（例：通胀会放大维修事件的成本）。

**正确做法**：每年从**完全相同的年初状态**出发，跑 **2³ = 8 种组合**，用 **Shapley 值**分摊。三项贡献严格相加等于实际总变化。引擎是纯函数，8 次调用的开销可忽略。

"关掉"的定义必须明确，否则组合跑不出来：

| 因素 | "开" | "关"（null） |
|---|---|---|
| 预算 | 用户当年的实际分配 | **均衡参考方案：每部门 3 枚** |
| 外部环境 | 用户当年所选环境 | **Baseline** |
| 随机事件 | 当年抽到的卡 | **No Major Event** |

基准局 = 三者全关。答辩话术：

> *"The contribution of each factor is calculated using counterfactual simulations, not manually assigned labels."*

若最终判定 Shapley 过于复杂，退而使用固定顺序 `预算 → 年度环境 → 随机事件` 逐步拆分，但**那时界面措辞必须改为"按计算顺序拆分的变化"，不得称为独立因果贡献**。
5. **下一年有多少 coins**，以及为什么是这个数

---

## 8. 最终 5 年报告

- Population and tax base
- Revenue and available budget
- Debt, interest, and fixed costs
- Six department results
- Service health and resident satisfaction
- Maintenance backlog and future repair risk
- **五年时间线**：每年的预算 / 外部环境 / 随机事件（假设路径完整披露）
- **What helped** 与 **What created risk** 两栏总结
- 四种结局：City Revival（≥52）/ A Narrow Second Term（42–51.9）/ Voted Out（<42）/ State Takeover
- **不显示准确率**——未来还没有真实结果可比较

### 破产判定改为现金流（本次改动）

原规则"债务 > 2.2× 年收入"= $250M+，靠爆雷根本走不到，形同虚设。改为：

> **可支配预算低于 8 枚（$8M）、必须举债才能维持最低服务 = 一个"困境年"。连续两个困境年 → 州政府接管，提前终局。**

这更贴近宾州 Act 47 的真实触发逻辑（看运营赤字与现金流，不是债务比率）。

---

## 9. 页面需要删除的旧内容

- ❌ "一种经济情况持续五年"的设计
- ❌ 默认已分好每部门 3 coins 的误导（改为从 0 开始 + Use balanced plan 按钮）
- ❌ 用户操作前就显示的五年预测结果
- ❌ 没有说明来源和影响的突然随机事件
- ❌ Future Scenario 页重复大段 Methodology（只留简短解释 + 链接）
- ❌ Homepage 直接运行模拟（首页只介绍两个模式）

---

## 10. 实现清单

| 层 | 改动 |
|---|---|
| `rules.py` | COIN_VALUE 回到 1.0；收入 $113M（$14.9M/万人）、人员 $73M + 刚性运营 $11M、债务 $140M、欠账起始 $15M；收入系数缩小约 4 倍；教育 0.5%/枚 + cap ±1.5%；新增 Climate Stress；破产改现金流；事件表常量 |
| `events.py`（新） | 9 张卡的定义、进池条件与效果函数，全部外置、可被管理员编辑 |
| `simulate.py` | 输入改为 `[{condition, allocation, eventId}] × 5`；逐年环境累乘；事件结算插入第 3 步；支付计划队列（避免败诉双重计算） |
| `attribution.py`（新） | 每年跑 8 种组合的 Shapley 归因，返回 budget / condition / event 三项贡献 |
| `test_engine.py` | 补：逐年环境、事件效果、条件卡两分支、现金流破产、seed 复现、**Shapley 三项之和 == 实际总变化**、教育封顶、败诉不双重计算 |
| API | `POST /api/simulate` 接口体更新；新增 `GET /api/events`（事件表公示用） |
| 前端 | 说明页（含那本账 + 事件表）、逐年环境选择器、从 0 开始的分配器 + balanced 按钮、抽卡动画、归因三色年报、终局时间线与假设路径 |
| 圣经 | 全部新数值 + 依据同步；页面 = 文档 = 引擎一套数 |
| 平衡 | 全部改完后重跑策略穷举，校准结局阈值 |

---

## 附：引用来源

- [City of Scranton 2025 Budget（总支出 $113,170,111.88）](https://scrantonpa.gov/wp-content/uploads/2024/10/FINAL-2025-City-of-Scranton-Budget-Submitted-to-City-Council.pdf)
- [Debt Plagues NE Pa. Cities — 债务偿付约 $10M / $111M 预算](https://www.nbcphiladelphia.com/local/debt-plagues-northeast-pennsylvania-cities/2086438/)
- [市政预算人员成本普遍占 70%+ — MuniTemps](https://www.munitemps.com/2025/06/26/municipal-budgeting-secrets-what-top-performing-cities-do-differently/)
- [City of Scranton — ARPA $68.7M](https://scrantonpa.gov/arpa/)
- [Scranton 拨 $1.5M ARPA 资金于托幼与教育补助](https://news.yahoo.com/scranton-allocates-1-5-million-201100475.html)
- [污水系统 $195M 成交 — PA PUC 批复](https://www.puc.pa.gov/press-release/2016/puc-grants-conditional-approval-for-sale-of-scranton-sewer-system-to-pennsylvania-american-water-company)
- [净得 $83M、逾 $40M 赎回高息债 — Governing](https://www.governing.com/archive/gov-scranton-recovery-fiscally-distressed.html)
- [$21M 判决 — Labor Relations Information System](https://lris.com/2013/09/scranton-policefire-unions-get-21m-judgment-against-city-may-seize-assets/)
- [和解接近 $30M — WHYY](https://whyy.org/articles/scranton-settles-on-payment-terms-for-2011-union-judgement/)
- [2023 洪灾损失逾 $10M — WVIA](https://www.wvia.org/news/local/2023-09-11/clean-up-underway-after-deadly-flooding-in-northeast-pa)
- [FEMA BRIC 补助 $2,717,213 — City of Scranton](https://scrantonpa.gov/scranton-makes-progress-on-multiple-stormwater-projects/)
- [S&P 升至投资级 BB+ → BBB−](https://fox56.com/news/local/sp-upgrades-scranton-to-investment-grade-status)
- [2024 年再升至 BBB+](https://fox56.com/news/local/scrantons-credit-rating-upgraded-to-a-reflecting-stronger-financial-outlook)
- [Scranton 2021 年疫情收入缺口 $4.4M — 2021 年预算文件](https://legistarweb-production.s3.amazonaws.com/uploads/attachment/pdf/752455/Ordinance_-_2020_Budget_2021.pdf)
- 六部门曲线的文献依据见 `系数依据表-v0.md`（FHWA / Chalfin & McCrary / TCRP 95 / JAMA / Census NRC / NBER w20118）

---

## 补充：结局页的「一条建议」与「难度公开」

### 为什么加

穷举实测：随机打法只有 **6.2%** 能拿到 Durable Turnaround。这个难度本身是对的——真要是随手一分钱就能救活，这个模拟器就没有说服力了。问题不在难度，在**可发现性**：用户输了一局，不知道该改什么，就不会打第二局。

### 1. 一条建议（`advice`）

由引擎生成，不由前端猜。函数 `simulate.one_thing_to_change()` 按优先级判断这一局最大的短板，返回两句话：

| 优先级 | 触发条件 | 指出的问题 |
|---|---|---|
| 1 | 州政府接管 | 连续两年现金流为负 |
| 2 | Legacy 未过线 且 教育年均 < 3 枚 | 教育投入不足 |
| 3 | Legacy 未过线 且 欠账高于起始值 | 维修欠账留给了下一任 |
| 4 | Term 未过线 且 治安年均 < 4 枚 | 治安砍得太狠 |
| 5 | Term 未过线 且 公交 ≤ 1.5 枚 | 公交跌破最低服务线 |
| 6 | 两条都过线 | 换 Slowdown / High Inflation 再打一次 |

措辞规则：单句不超过 26 个词，无术语。有测试（`test_advice_is_written_in_short_plain_sentences`）守着，写长了会红。

### 2. 难度公开面板（`DifficultyPanel`）

**默认折叠**，标题是「Was that supposed to be this hard?」。

- 开局前不能出现——那就是发答案。
- 结束后点开——把「是不是我太笨」变成「原来这事本来就难」。

面板里三样东西：

1. 400 局随机预算的结局分布（横条图，用户自己的结局高亮）
2. 四种「人真的会想出来的」预算及其实际得分，其中两种成功
3. 成功配方一句话：治安/工程各 4–5 枚，教育不低于 3 枚，公园住房砍到 1–2 枚

### 数据来源与可重跑

所有数字由 `python -m engine.sweep` 实测生成，写进 `rules.OUTCOME_ODDS` / `rules.REFERENCE_RUNS`。两个测试守着：

- `test_published_odds_still_match_the_current_rules` —— 改了任何系数而没重跑 sweep，测试立刻失败
- `test_published_reference_runs_still_reproduce` —— 四个样例预算的 Term/Legacy 必须精确复现

所以页面上展示给用户的概率永远和当前规则一致，不会变成一句过期的宣传语。

---

## 补充：结局页的「大白话解释」（唯一用到 AI 的地方）

### 边界：AI 不碰引擎

引擎必须确定性，否则 Historical Backtest 没有意义，结果也不可复现。所以 AI 只做一件事：**把引擎已经算好的数字，换成人话说一遍**。它不计算、不判分、不改任何状态。

三层保证：

1. `explain.fact_sheet()` 从引擎报告里抽出事实，模型只能看到这张表。表里没有的数字，它写出来就是错的。
2. 系统提示写死「Every number you write must appear in the FACTS」，并列了一串禁用词（fiscal / revenue / discretionary / threshold / coefficient …）。
3. **每个问题都有一条纯 Python 写的兜底答案。** 没配 key、网络不通、超时、限流、模型拒答——面板照常回答，用户看不出区别。

### 四个预设问题

用用户自己会说的话，不用产品术语：

| 问题 | 回答什么 |
|---|---|
| What just happened? | 两个分数分别是什么、各自过没过线、为什么要分开算 |
| Why did my coins change? | 税收 → 固定开支 → 利息 → 剩下的才是你的金币 |
| Did people come or go? | 人口变化多少、满意度 55 这条线是怎么回事 |
| What should I do differently? | 直接引用引擎给的那条建议 |

下面另有自由输入框。没有 key 时自由提问也会得到兜底答案，不会卡住。

### 配置

`server/.env`（已在 .gitignore 里）：

```
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

不填也能跑，功能不缺，只是措辞是模板的。答辩时这句话本身就是卖点：**AI 是可选的锦上添花，不是依赖**。

### 测试（`server/test_explain.py`，12 条）

- 五种打法 × 四个问题，无 key 全部有答案
- 答案里不许出现 14 个术语词中的任何一个
- 单句不超过 30 个词
- 不许写 "the player" / "the user"，只准说 "you"
- fact sheet 的每个数字必须等于引擎报告里的对应字段
- 模型调用失败时必须退回模板而不是抛异常
