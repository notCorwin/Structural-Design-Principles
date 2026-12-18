<a id="ch-g"></a>

# 附录 G　预应力曲线钢筋由锚具变形、钢筋回缩和接缝压缩引起的考虑反向摩擦后的预应力损失简化计算

[规范总目](../README.md) · [JTG 3362—2018 目录](README.md) · [上一章](F.md) · [下一章](H.md) · [PDF 第 144 页][p144]

<a id="c-g-0-1"></a>
**[G.0.1][p144]**　后张法预应力混凝土受弯构件应计算由锚具变形、钢筋回缩等引起反向摩擦后的预应力损失。反向摩擦的管道摩擦系数可假定与正向摩擦的相同。

<a id="c-g-0-2"></a>
**[G.0.2][p144]**　反向摩擦影响长度 $l_\mathrm{f}$（[图 G.0.2](#fig-g-0-2)）可按下列公式计算：

<a id="eq-g-0-2-1"></a>

$$
l_\mathrm{f}=\sqrt{\frac{\sum\Delta l\cdot E_\mathrm{p}}{\Delta\sigma_\mathrm{d}}} \tag{G.0.2-1}
$$

式中：$\Delta\sigma_\mathrm{d}$ ——单位长度由管道摩擦引起的预应力损失，按下列公式计算：

<a id="eq-g-0-2-2"></a>

$$
\Delta\sigma_\mathrm{d}=\frac{\sigma_\mathrm{con}-\sigma_l}{l} \tag{G.0.2-2}
$$

$\sigma_\mathrm{con}$ ——张拉端锚下控制应力，按本规范[第 6.1.4 条](06.md#c-6-1-4)的规定采用（MPa）；

$\sigma_l$ ——预应力钢筋扣除沿途摩擦损失后锚固端应力（MPa）；

$l$ ——张拉端至锚固端的距离（mm）。

当 $l_\mathrm{f}\leqslant l$ 时，预应力钢筋离张拉端 $x$ 处考虑反向摩擦后的预应力损失 $\Delta\sigma_\mathrm{x}(\sigma_{l2})$，可按下列公式计算：

<a id="eq-g-0-2-3"></a>

$$
\Delta\sigma_{x}(\sigma_{l2})=\Delta\sigma\frac{l_\mathrm{f}-x}{l_\mathrm{f}} \tag{G.0.2-3}
$$

<a id="eq-g-0-2-4"></a>

$$
\Delta\sigma=2\Delta\sigma_\mathrm{d}l_\mathrm{f} \tag{G.0.2-4}
$$

式中，$\Delta\sigma$ 为当 $l_\mathrm{f}\leqslant l$ 时在 $l_\mathrm{f}$ 影响范围内，预应力钢筋考虑反向摩擦后在张拉端锚下的预应力损失值。

如 $x\geqslant l_\mathrm{f}$，表示 $x$ 处预应力钢筋不受反向摩擦的影响。

当 $l_\mathrm{f}>l$ 时，预应力钢筋离张拉端 $x'$ 处考虑反向摩擦后的预拉力损失 $\Delta\sigma'_\mathrm{x}(\sigma'_{l2})$，可按下列公式计算：

<a id="eq-g-0-2-5"></a>

$$
\Delta\sigma'_{x}(\sigma'_{l2})=\Delta\sigma'-2x'\Delta\sigma_\mathrm{d} \tag{G.0.2-5}
$$

式中 $\Delta\sigma'$ 为当 $l_\mathrm{f}>l$ 时在 $l$ 范围内，预应力钢筋考虑反向摩擦后在张拉端锚下的预应力损失值，可按以下方法求得：令[图 G.0.2](#fig-g-0-2) 中“$ca'bd$”等腰梯形面积 $A=\sum\Delta l\cdot E_\mathrm{p}$，试算得到 $cd$，则 $\Delta\sigma'=cd$。

<a id="c-g-0-3"></a>
**[G.0.3][p144]**　同一根预应力钢筋两端张拉（分别张拉或同时张拉）且反向摩擦损失影响长度有重叠时，在重叠范围内同一截面扣除正摩擦和回缩反向摩擦损失后预应力钢筋的应力可取：两端分别张拉、锚固，分别计算正摩擦和回缩反向摩擦损失，分别将张拉端锚下控制应力减去上述应力计算结果所得较大值。

![图 G.0.2　考虑反向摩擦后钢筋预应力损失计算示意](fig/G.0.2.png)

<a id="fig-g-0-2"></a>
**[图 G.0.2][p145]　考虑反向摩擦后钢筋预应力损失计算示意**

图中：$caa'$ 表示预应力钢筋扣除管道正摩擦损失后的应力分布线。

$eaa'$ 表示 $l_\mathrm{f}\leqslant l$ 时，预应力钢筋扣除管道正摩擦和回缩（考虑反向摩擦）损失后的应力分布线。

$db$ 表示 $l_\mathrm{f}>l$ 时，预应力钢筋扣除管道正摩擦和回缩（考虑反向摩擦）损失后的应力分布线。

$cae$ 为等腰三角形；$ca'bd$ 为等腰梯形。

---

[规范总目](../README.md) · [JTG 3362—2018 目录](README.md) · [上一章](F.md) · [下一章](H.md)

[p144]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=144
[p145]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=145
