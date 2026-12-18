<a id="ch-j"></a>

# 附录 J　允许开裂的 B 类预应力混凝土受弯构件受压区高度计算

[规范总目](../README.md) · [JTG 3362—2018 目录](README.md) · [上一章](H.md) · [下一章](wording.md) · [PDF 第 147 页][p147]

<a id="c-j-0-1"></a>
**[J.0.1][p147]**　T 形和 I 形截面预应力混凝土受弯构件，其受压区高度 $x$ 可按下列公式计算（参见[图 7.1.4](07.md#fig-7-1-4)）：

<a id="eq-j-0-1-1"></a>

$$
Ax^3+Bx^2+Cx+D=0 \tag{J.0.1-1}
$$

<a id="eq-j-0-1-2"></a>

$$
A=b \tag{J.0.1-2}
$$

<a id="eq-j-0-1-3"></a>

$$
B=3be_\mathrm{N} \tag{J.0.1-3}
$$

<a id="eq-j-0-1-4"></a>

$$
C=3b_0h'_\mathrm{f}(2e_\mathrm{N}+h'_\mathrm{f})+6\alpha_\mathrm{EP}(A_\mathrm{p}g_\mathrm{p}+A'_\mathrm{p}g'_\mathrm{p})+6\alpha_\mathrm{ES}(A_\mathrm{s}g_\mathrm{s}+A'_\mathrm{s}g'_\mathrm{s}) \tag{J.0.1-4}
$$

<a id="eq-j-0-1-5"></a>

$$
\begin{aligned}D={}&-b_0{h'_\mathrm{f}}^2(3e_\mathrm{N}+2h'_\mathrm{f})-6\alpha_\mathrm{EP}(A_\mathrm{p}h_\mathrm{p}g_\mathrm{p}+A'_\mathrm{p}a'_\mathrm{p}g'_\mathrm{p})\\&-6\alpha_\mathrm{ES}(A_\mathrm{s}h_\mathrm{s}g_\mathrm{s}+A'_\mathrm{s}a'_\mathrm{s}g'_\mathrm{s})\end{aligned} \tag{J.0.1-5}
$$

计算 $A$、$B$、$C$、$D$ 后，代入[式（J.0.1-1）](#eq-j-0-1-1)解得 $x$。

对于矩形截面预应力混凝土受弯构件，令[式（J.0.1-4）](#eq-j-0-1-4)、[式（J.0.1-5）](#eq-j-0-1-5)中的 $h'_\mathrm{f}$ 等于零。

式中：$b$ ——T 形和 I 形截面的腹板宽度或矩形截面的宽度；

$e_\mathrm{N}$ ——$N_\mathrm{p0}$ 作用点至截面受压区边缘的距离；

$b_0$ ——T 形和 I 形截面受压翼缘宽度与腹板宽度之差，$b_0=b'_\mathrm{f}-b$；

$h'_\mathrm{f}$ ——T 形和 I 形截面受压翼缘厚度；

$h_\mathrm{p}$、$h_\mathrm{s}$ ——受拉区预应力钢筋重心、普通钢筋重心至受压区边缘的距离；

$g_\mathrm{p}$、$g_\mathrm{s}$ ——受拉区预应力钢筋重心、普通钢筋重心至 $N_\mathrm{p0}$ 作用点的距离，$g_\mathrm{p}=h_\mathrm{p}+e_\mathrm{N}$，$g_\mathrm{s}=h_\mathrm{s}+e_\mathrm{N}$；

$a'_\mathrm{p}$、$a'_\mathrm{s}$ ——受压区预应力钢筋重心、普通钢筋重心至受压区边缘的距离；

$g'_\mathrm{p}$、$g'_\mathrm{s}$ ——受压区预应力钢筋重心、普通钢筋重心至 $N_\mathrm{p0}$ 作用点的距离，$g'_\mathrm{p}=a'_\mathrm{p}+e_\mathrm{N}$，$g'_\mathrm{s}=a'_\mathrm{s}+e_\mathrm{N}$。

注：1. 受压区普通钢筋的应力应符合 $\alpha_\mathrm{ES}\sigma_\mathrm{cc}\leqslant f'_\mathrm{sd}$ 的要求，当 $\alpha_\mathrm{ES}\sigma_\mathrm{co}>f'_\mathrm{sd}$ 时，[式（J.0.1-4）](#eq-j-0-1-4)、[式（J.0.1-5）](#eq-j-0-1-5)中的 $A'_\mathrm{s}$ 应以 $\frac{f'_\mathrm{sd}}{\alpha_\mathrm{ES}\sigma_\mathrm{cc}}A'_\mathrm{s}$ 代替，此处 $f'_\mathrm{sd}$ 为普通钢筋抗压强度设计值，$\sigma_\mathrm{cc}$ 为受压区普通钢筋合力点处混凝土压应力，可按[式（7.1.4-1）](07.md#eq-7-1-4-1)计算，但式中 $C$ 改用该钢筋合力点至开裂截面重心轴的距离。

**2**　当受压区预应力钢筋为拉应力［$(\alpha_\mathrm{EP}\sigma_\mathrm{cc}-\sigma'_\mathrm{p0})$ 为负］时，[式（J.0.1-4）](#eq-j-0-1-4)、[式（J.0.1-5）](#eq-j-0-1-5)中含 $A'_\mathrm{p}$ 项前面的正号应改为负号，此处 $\sigma_\mathrm{cc}$ 为受压区预应力钢筋合力点处混凝土的压应力。

**3**　当受压区未设预应力钢筋或普通钢筋时，[式（J.0.1-4）](#eq-j-0-1-4)、[式（J.0.1-5）](#eq-j-0-1-5)中的 $A'_\mathrm{p}$ 项或 $A'_\mathrm{s}$ 项等于零。

---

[规范总目](../README.md) · [JTG 3362—2018 目录](README.md) · [上一章](H.md) · [下一章](wording.md)

[p147]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=147
