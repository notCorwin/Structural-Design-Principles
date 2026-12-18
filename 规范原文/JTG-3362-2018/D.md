<a id="ch-d"></a>

# 附录 D　温差作用效应计算公式

[规范总目](../README.md) · [JTG 3362—2018 目录](README.md) · [上一章](C.md) · [下一章](E.md) · [PDF 第 137 页][p137]

<a id="c-d-0-1"></a>
**[D.0.1][p137]**　简支梁温差应力按下列公式计算（[图 D.0.1](#fig-d-0-1)）：

<a id="eq-d-0-1-1"></a>

$$
N_\mathrm{t}=\sum A_{y} t_{y}\alpha_\mathrm{c}E_\mathrm{c} \tag{D.0.1-1}
$$

<a id="eq-d-0-1-2"></a>

$$
M_\mathrm{t}^0=-\sum A_{y} t_{y}\alpha_\mathrm{c} E_\mathrm{c}e_{y} \tag{D.0.1-2}
$$

**1）**　正温差应力

<a id="eq-d-0-1-3"></a>

$$
\sigma_\mathrm{t}=-\frac{N_\mathrm{t}}{A_0}+\frac{M_\mathrm{t}^0}{I_0}y+t_{y}\alpha_\mathrm{c}E_\mathrm{c} \tag{D.0.1-3}
$$

**2）**　反温差应力，[式（D.0.1-1）](#eq-d-0-1-1)～[式（D.0.1-3）](#eq-d-0-1-3)内 $t_y$ 取负值，按[式（D.0.1-3）](#eq-d-0-1-3)计算。

式中：$A_y$ ——截面内的单元面积；

$t_y$ ——单元面积 $A_y$ 内温差梯度平均值，均以正值代入；

$\alpha_\mathrm{c}$ ——混凝土线膨胀系数，按《公路桥涵设计通用规范》（JTG D60—2015）的规定采用；

$E_\mathrm{c}$ ——混凝土弹性模量；

$y$ ——计算应力点至换算截面重心轴的距离，重心轴以上取正值，以下取负值；

$e_y$ ——单元面积 $A_y$ 重心至换算截面重心轴的距离，重心轴以上取正值，以下取负值；

$A_0$、$I_0$ ——换算截面面积和惯性矩。

![图 D.0.1　温差计算](fig/D.0.1.png)

<a id="fig-d-0-1"></a>
**[图 D.0.1][p137]　温差计算**

<a id="c-d-0-2"></a>
**[D.0.2][p137]**　连续梁温差应力尚应计入温度作用次弯矩 $M'_\mathrm{t}$，此时[式（D.0.1-3）](#eq-d-0-1-3)右边第 2 项内弯矩 $M_\mathrm{t}^0$ 应改以 $M_\mathrm{t}=M'_\mathrm{t}+M_\mathrm{t}^0$ 代之。

---

[规范总目](../README.md) · [JTG 3362—2018 目录](README.md) · [上一章](C.md) · [下一章](E.md)

[p137]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020230330561291441977.pdf#page=137
