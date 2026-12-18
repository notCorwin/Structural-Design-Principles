<a id="ch-c"></a>

# 附录 C　混凝土收缩应变和徐变系数计算及钢筋松弛损失中间值与终极值的比值

[规范总目](../README.md) · [JTG 3362—2018 目录](README.md) · [上一章](B.md) · [下一章](D.md) · [PDF 第 133 页][p133]

<a id="c-c-1"></a>

## [C.1][p133]　收缩应变

<a id="c-c-1-1"></a>
**[C.1.1][p133]**　混凝土的收缩应变可按下列公式计算：

<a id="eq-c-1-1-1"></a>

$$
\varepsilon_\mathrm{cs}(t,t_\mathrm{s})=\varepsilon_\mathrm{cs0}\cdot\beta_\mathrm{s}(t-t_\mathrm{s}) \tag{C.1.1-1}
$$

<a id="eq-c-1-1-2"></a>

$$
\varepsilon_\mathrm{cs0}=\varepsilon_\mathrm{s}(f_\mathrm{cm})\cdot\beta_\mathrm{RH} \tag{C.1.1-2}
$$

<a id="eq-c-1-1-3"></a>

$$
\varepsilon_\mathrm{s}(f_\mathrm{cm})=[160+10\beta_\mathrm{sc}(9-f_\mathrm{cm}/f_\mathrm{cm0})]\cdot10^{-6} \tag{C.1.1-3}
$$

<a id="eq-c-1-1-4"></a>

$$
\beta_\mathrm{RH}=1.55[1-(RH/RH_0)^3] \tag{C.1.1-4}
$$

<a id="eq-c-1-1-5"></a>

$$
\beta_\mathrm{s}(t-t_\mathrm{s})=\left[\frac{(t-t_\mathrm{s})/t_1}{350(h/h_0)^2+(t-t_\mathrm{s})/t_1}\right]^{0.5} \tag{C.1.1-5}
$$

式中：$t$ ——计算考虑时刻的混凝土龄期（d）；

$t_\mathrm{s}$ ——收缩开始时的混凝土龄期（d），可假定为 3～7 d；

$\varepsilon_\mathrm{cs}(t,t_\mathrm{s})$ ——收缩开始时的龄期为 $t_\mathrm{s}$，计算考虑的龄期为 $t$ 时的收缩应变；

$\varepsilon_\mathrm{cs0}$ ——名义收缩系数；

$\beta_\mathrm{s}$ ——收缩随时间发展的系数；

$f_\mathrm{cm}$ ——强度等级 C25～C50 混凝土在 28 d 龄期时的平均圆柱体抗压强度（MPa），$f_\mathrm{cm}=0.8f_\mathrm{cu,k}+8\,\mathrm{MPa}$；

$f_\mathrm{cu,k}$ ——龄期为 28 d，具有 95% 保证率的混凝土立方体抗压强度标准值（MPa）；

$\beta_\mathrm{RH}$ ——与年平均相对湿度相关的系数，[式（C.1.1-4）](#eq-c-1-1-4)适用于 $40\%\leqslant RH<99\%$；

$RH$ ——环境年平均相对湿度（%）；

$\beta_\mathrm{sc}$ ——依水泥种类而定的系数，对一般的硅酸盐类水泥或快硬水泥，$\beta_\mathrm{sc}=5.0$；

$h$ ——构件理论厚度（mm），$h=2A/u$，$A$ 为构件截面面积，$u$ 为构件与大气接触的周边长度；

$RH_0=100\%$；$h_0=100\,\mathrm{mm}$；$t_1=1\,\mathrm{d}$；$f_\mathrm{cm0}=10\,\mathrm{MPa}$。

<a id="c-c-1-2"></a>
**[C.1.2][p133]**　强度等级 C25～C50 混凝土的名义收缩系数 $\varepsilon_\mathrm{cs0}$，可采用按[式（C.1.1-2）](#eq-c-1-1-2)算得的[表 C.1.2](#tab-c-1-2) 所列数值。

<a id="tab-c-1-2"></a>
**[表 C.1.2][p134]　混凝土名义收缩系数 $\varepsilon_\mathrm{cs0}$（$\times 10^{-3}$）**

| 40%≤RH＜70% | 70%≤RH＜99% |
| --- | --- |
| 0.529 | 0.310 |

注：1. 本表适用于一般硅酸盐类水泥或快硬水泥配制而成的混凝土。

**2**　本表适用于季节性变化的平均温度 −20～＋40℃。

**3**　对强度等级为 C50 及以上混凝土，表列数值应乘以 $\sqrt{\frac{32.4}{f_\mathrm{ck}}}$，式中 $f_\mathrm{ck}$ 为混凝土轴心抗压强度标准值（MPa）。

<a id="c-c-1-3"></a>
**[C.1.3][p134]**　在桥梁设计中当需考虑收缩影响或计算阶段预应力损失时，混凝土收缩应变值可按下列步骤计算：

**1**　按[式（C.1.1-5）](#eq-c-1-1-5)计算从 $t_\mathrm{s}$ 到 $t$、$t_\mathrm{s}$ 到 $t_0$ 的收缩应变发展系数 $\beta_\mathrm{s}(t-t_\mathrm{s})$、$\beta_\mathrm{s}(t_0-t_\mathrm{s})$，当计算 $\beta_\mathrm{s}(t_0-t_\mathrm{s})$ 时，公式中的 $t$ 均改用 $t_0$。其中 $t$ 为计算收缩应变考虑时刻的混凝土龄期（d），$t_0$ 为桥梁结构开始受收缩影响时刻或预应力钢筋传力锚固时刻的混凝土龄期（d），$t_\mathrm{s}$ 为收缩开始时（养护期结束时）的混凝土龄期，设计时可取 3～7 d，$t>t_0\geqslant t_\mathrm{s}$。

**2**　按下列公式计算自 $t_0$ 至 $t$ 时的收缩应变值 $\varepsilon_\mathrm{cs}(t,t_0)$：

<a id="eq-c-1-3"></a>

$$
\varepsilon_\mathrm{cs}(t,t_0)=\varepsilon_\mathrm{cs0}[\beta_\mathrm{s}(t-t_\mathrm{s})-\beta_\mathrm{s}(t_0-t_\mathrm{s})] \tag{C.1.3}
$$

式中的名义收缩系数 $\varepsilon_\mathrm{cs0}$ 按[表 C.1.2](#tab-c-1-2) 采用。

<a id="c-c-2"></a>

## [C.2][p134]　徐变系数

<a id="c-c-2-1"></a>
**[C.2.1][p134]**　混凝土的徐变系数可按下列公式计算：

<a id="eq-c-2-1-1"></a>

$$
\phi(t,t_0)=\phi_0\cdot\beta_\mathrm{c}(t-t_0) \tag{C.2.1-1}
$$

<a id="eq-c-2-1-2"></a>

$$
\phi_0=\phi_\mathrm{RH}\cdot\beta(f_\mathrm{cm})\cdot\beta(t_0) \tag{C.2.1-2}
$$

<a id="eq-c-2-1-3"></a>

$$
\phi_\mathrm{RH}=1+\frac{1-RH/RH_0}{0.46(h/h_0)^{\frac{1}{3}}} \tag{C.2.1-3}
$$

<a id="eq-c-2-1-4"></a>

$$
\beta(f_\mathrm{cm})=\frac{5.3}{(f_\mathrm{cm}/f_\mathrm{cm0})^{0.5}} \tag{C.2.1-4}
$$

<a id="eq-c-2-1-5"></a>

$$
\beta(t_0)=\frac{1}{0.1+(t_0/t_1)^{0.2}} \tag{C.2.1-5}
$$

<a id="eq-c-2-1-6"></a>

$$
\beta_\mathrm{c}(t-t_0)=\left[\frac{(t-t_0)/t_1}{\beta_\mathrm{H}+(t-t_0)/t_1}\right]^{0.3} \tag{C.2.1-6}
$$

<a id="eq-c-2-1-7"></a>

$$
\beta_\mathrm{H}=150\left[1+\left(1.2\frac{RH}{RH_0}\right)^{18}\right]\frac{h}{h_0}+250\leqslant 1\,500 \tag{C.2.1-7}
$$

式中：$t_0$ ——加载时的混凝土龄期（d）；

$t$ ——计算考虑时刻的混凝土龄期（d）；

$\phi(t,t_0)$ ——加载龄期为 $t_0$，计算考虑龄期为 $t$ 时的混凝土徐变系数；

$\phi_0$ ——名义徐变系数；

$\beta_\mathrm{c}$ ——加载后徐变随时间发展的系数。

式中 $f_\mathrm{cm}$、$f_\mathrm{cm0}$、$RH$、$RH_0$、$h$、$h_0$、$t_1$ 的意义及其采用值与本规范[第 C.1.1 条](#c-c-1-1)相同。

<a id="c-c-2-2"></a>
**[C.2.2][p135]**　强度等级 C25～C50 混凝土的名义徐变系数 $\phi_0$，可采用按[式（C.2.1-2）](#eq-c-2-1-2)算得的[表 C.2.2](#tab-c-2-2) 所列数值。

<a id="tab-c-2-2"></a>
**[表 C.2.2][p135]　混凝土名义徐变系数 $\phi_0$**

<table>
<thead>
<tr><th rowspan="3">加载龄期（d）</th><th colspan="4">40%≤RH＜70%</th><th colspan="4">70%≤RH＜99%</th></tr>
<tr><th colspan="4">理论厚度 h（mm）</th><th colspan="4">理论厚度 h（mm）</th></tr>
<tr><th>100</th><th>200</th><th>300</th><th>≥600</th><th>100</th><th>200</th><th>300</th><th>≥600</th></tr>
</thead>
<tbody>
<tr><td>3</td><td>3.90</td><td>3.50</td><td>3.31</td><td>3.03</td><td>2.83</td><td>2.65</td><td>2.56</td><td>2.44</td></tr>
<tr><td>7</td><td>3.33</td><td>3.00</td><td>2.82</td><td>2.59</td><td>2.41</td><td>2.26</td><td>2.19</td><td>2.08</td></tr>
<tr><td>14</td><td>2.92</td><td>2.62</td><td>2.48</td><td>2.27</td><td>2.12</td><td>1.99</td><td>1.92</td><td>1.83</td></tr>
<tr><td>28</td><td>2.56</td><td>2.30</td><td>2.17</td><td>1.99</td><td>1.86</td><td>1.74</td><td>1.69</td><td>1.60</td></tr>
<tr><td>60</td><td>2.21</td><td>1.99</td><td>1.88</td><td>1.72</td><td>1.61</td><td>1.51</td><td>1.46</td><td>1.39</td></tr>
<tr><td>90</td><td>2.05</td><td>1.84</td><td>1.74</td><td>1.59</td><td>1.49</td><td>1.39</td><td>1.35</td><td>1.28</td></tr>
</tbody>
</table>

注：1. 本表适用于一般硅酸盐类水泥或快硬水泥配制而成的混凝土。

**2**　本表适用于季节性变化的平均温度 −20～＋40℃。

**3**　对强度等级 C50 及以上混凝土，表列数值应乘以 $\sqrt{\frac{32.4}{f_\mathrm{ck}}}$，式中 $f_\mathrm{ck}$ 为混凝土轴心抗压强度标准值（MPa）。

**4**　构件的实际理论厚度和加载龄期为表列中间值时，混凝土名义徐变系数按直线内插法求得。

<a id="c-c-2-3"></a>
**[C.2.3][p135]**　在桥梁设计中需考虑徐变影响或计算阶段预应力损失时，混凝土的徐变系数值可按下列步骤计算：

**1**　按[式（C.2.1-7）](#eq-c-2-1-7)计算 $\beta_\mathrm{H}$，计算时式中的年平均相对湿度 $RH$，当在 $40\%\leqslant RH<70\%$ 时，取 $RH=55\%$；当在 $70\%\leqslant RH<99\%$ 时，取 $RH=80\%$。

**2**　根据计算徐变所考虑的龄期 $t$、加载龄期 $t_0$ 及已算得的 $\beta_\mathrm{H}$，按[式（C.2.1-6）](#eq-c-2-1-6)计算徐变发展系数 $\beta_\mathrm{c}(t-t_0)$。

**3**　根据 $\beta_\mathrm{c}(t-t_0)$ 和[表 C.2.2](#tab-c-2-2) 所列名义徐变系数（必要时用内插求得），按[式（C.2.1-1）](#eq-c-2-1-1)计算徐变系数 $\phi(t,t_0)$。

注：当实际的加载龄期超过[表 C.2.2](#tab-c-2-2) 给出的 90 d 时，其混凝土名义徐变系数可按 $\phi'_0=\phi_0\beta(t'_0)/\beta(t_0)$ 求得，式中 $\phi_0$ 为[表 C.2.2](#tab-c-2-2) 所列名义徐变系数，$\beta(t'_0)$ 和 $\beta(t_0)$ 按[式（C.2.1-5）](#eq-c-2-1-5)计算，其中 $t_0$ 为表列加载龄期，$t'_0$ 为 90 d 以外计算所需的加载龄期。

<a id="c-c-2-4"></a>
**[C.2.4][p135]**　掺加粉煤灰的混凝土宜通过徐变试验获得符合混凝土材料组成特点的徐变系数。当缺乏足够的试验资料时，掺加粉煤灰的混凝土的徐变系数可按[式（C.2.4）](#eq-c-2-4)计算：

<a id="eq-c-2-4"></a>

$$
\phi(t,t_0)=\phi(\alpha,t_0)\cdot\phi_0\cdot\beta_\mathrm{c}(t-t_0) \tag{C.2.4}
$$

式中，$\phi(\alpha,t_0)$ 为粉煤灰混凝土名义徐变修正系数，根据粉煤灰掺量 $\alpha$ 和加载龄期 $t_0$ 采用[表 C.2.4](#tab-c-2-4) 所列数值，$\phi_0$、$\beta_\mathrm{c}(t-t_0)$ 应按[第 C.2.1 条](#c-c-2-1)的规定计算。

<a id="tab-c-2-4"></a>
**[表 C.2.4][p136]　粉煤灰混凝土名义徐变修正系数 $\phi(\alpha,t_0)$**

<table>
<thead>
<tr><th rowspan="2">加载龄期 t<sub>0</sub>（d）</th><th colspan="3">掺量 α（%）</th></tr>
<tr><th>10</th><th>20</th><th>30</th></tr>
</thead>
<tbody>
<tr><td>7</td><td>0.80</td><td>0.65</td><td>0.53</td></tr>
<tr><td>14</td><td>0.70</td><td>0.55</td><td>0.45</td></tr>
<tr><td>28</td><td>0.64</td><td>0.50</td><td>0.41</td></tr>
<tr><td>60</td><td>0.60</td><td>0.47</td><td>0.38</td></tr>
<tr><td>90</td><td>0.58</td><td>0.46</td><td>0.37</td></tr>
</tbody>
</table>

注：1. 掺量 $\alpha$ 为质量百分比。

**2**　计算时构件的粉煤灰掺量和加载龄期为表列中间值时，修正系数可按直线内插法求得。

<a id="c-c-3"></a>

## [C.3][p136]　钢筋松弛损失中间值与终极值的比值

<a id="c-c-3-1"></a>
**[C.3.1][p136]**　当需分阶段计算钢筋松弛损失时，其中间值应根据建立预应力的时间按[表 C.3.1](#tab-c-3-1) 确定。钢筋松弛损失的终极值应按[第 6.2.6 条](06.md#c-6-2-6)计算。

<a id="tab-c-3-1"></a>
**[表 C.3.1][p136]　钢筋松弛损失中间值与终极值的比值**

| 时间（d） | 2 | 10 | 20 | 30 | 40 |
| --- | --- | --- | --- | --- | --- |
| 比值 | 0.50 | 0.61 | 0.74 | 0.87 | 1.00 |

---

[规范总目](../README.md) · [JTG 3362—2018 目录](README.md) · [上一章](B.md) · [下一章](D.md)

[p133]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=133
[p134]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=134
[p135]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=135
[p136]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=136
