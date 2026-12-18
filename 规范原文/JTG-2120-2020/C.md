<a id="ch-c"></a>

# 附录 C　分项系数确定方法

[规范总目](../README.md) · [JTG 2120—2020 目录](README.md) · [上一章](B.md) · [下一章](wording.md) · [PDF 第 46 页][p46]

<a id="c-c-1"></a>

## [C.1][p46]　一般规定

<a id="c-c-1-1"></a>
**[C.1.1][p46]**　按本附录进行可靠度分析和设计时，应具备下列条件：

**1**　建立了所考虑极限状态的方程；

**2**　基本变量具有准确、可靠的统计数据及概率分布。

<a id="c-c-1-2"></a>
**[C.1.2][p46]**　两个及两个以上可变作用参与组合时，可采用塔克斯特拉（Turkstra）规则进行组合。

<a id="c-c-2"></a>

## [C.2][p46]　可靠指标计算

<a id="c-c-2-1"></a>
**[C.2.1][p46]**　可靠指标计算宜采用考虑基本（或综合）变量概率分布类型的一次可靠度方法，也可采用其他方法。

<a id="c-c-2-2"></a>
**[C.2.2][p46]**　采用一次可靠度方法计算可靠指标时，应符合下列规定：

**1**　仅有抗力和作用效应两个相互独立的变量且均服从正态分布时，可靠指标按下式计算：

<a id="eq-c-2-2-1"></a>

$$
\beta=\frac{\mu_\mathrm{R}-\mu_\mathrm{S}}{\sqrt{\sigma_\mathrm{R}^2+\sigma_\mathrm{S}^2}} \tag{C.2.2-1}
$$

式中：

$\beta$ ——可靠指标；

$\mu_\mathrm{R},\mu_\mathrm{S}$ ——抗力和作用效应的平均值；

$\sigma_\mathrm{R},\sigma_\mathrm{S}$ ——抗力和作用效应的标准差。

**2**　极限状态方程为[式（4.3.5-1）](04.md#eq-4-3-5-1)且有多个相互独立的非正态基本变量时，可靠指标按下列公式迭代计算：

<a id="eq-c-2-2-2"></a>

$$
\beta=\frac{g(x_1^\ast,x_2^\ast,\cdots,x_n^\ast)+\sum_{j=1}^n\left.\frac{\partial g}{\partial X_j}\right|_P(\mu_{X_j^\prime}-x_j^\ast)}{\sqrt{\sum_{j=1}^n\left(\left.\frac{\partial g}{\partial X_j}\right|_P\sigma_{X_j^\prime}\right)^2}} \tag{C.2.2-2}
$$

<a id="eq-c-2-2-3"></a>

$$
\alpha_{X_i^\prime}=-\frac{\left.\frac{\partial g}{\partial X_i}\right|_P\sigma_{X_i^\prime}}{\sqrt{\sum_{j=1}^n\left(\left.\frac{\partial g}{\partial X_j}\right|_P\sigma_{X_j^\prime}\right)^2}}\qquad(i=1,2,\cdots,n) \tag{C.2.2-3}
$$

<a id="eq-c-2-2-4"></a>

$$
x_i^\ast=\mu_{X_i^\prime}+\beta\alpha_{X_i^\prime}\sigma_{X_i^\prime}\qquad(i=1,2,\cdots,n) \tag{C.2.2-4}
$$

<a id="eq-c-2-2-5"></a>

$$
\mu_{X_i^\prime}=x_i^\ast-\Phi^{-1}[F_{X_i}(x_i^\ast)]\sigma_{X_i^\prime}\qquad(i=1,2,\cdots,n) \tag{C.2.2-5}
$$

<a id="eq-c-2-2-6"></a>

$$
\sigma_{X_i^\prime}=\frac{\varphi\{\Phi^{-1}[F_{X_i}(x_i^\ast)]\}}{f_{X_i}(x_i^\ast)}\qquad(i=1,2,\cdots,n) \tag{C.2.2-6}
$$

式中：

$g(\cdot)$ ——功能函数，包括计算模式不确定性；

$X_i$ ——基本变量；

$x_i^\ast$ ——基本变量 $X_i$ 的验算点坐标值；

$\left.\frac{\partial g}{\partial X_i}\right|_P$ ——功能函数的一阶偏导数在验算点 $P$ 处的值；

$\mu_{X_i^\prime}$、$\sigma_{X_i^\prime}$ ——基本变量 $X_i$ 的当量正态化变量 $X_i^\prime$ 的平均值和标准差；

$f_{X_i}(\cdot)$、$F_{X_i}(\cdot)$ ——基本变量 $X_i$ 的概率密度函数和概率分布函数；

$\varphi(\cdot)$、$\Phi(\cdot)$、$\Phi^{-1}(\cdot)$ ——标准正态随机变量的概率密度函数、概率分布函数和概率分布函数的反函数。

**3**　极限状态方程为[式（4.3.5-1）](04.md#eq-4-3-5-1)且有多个相关的非正态基本变量时，将[式（C.2.2-2）](#eq-c-2-2-2)和[式（C.2.2-3）](#eq-c-2-2-3)用下面的公式替换后进行可靠指标迭代计算：

<a id="eq-c-2-2-7"></a>

$$
\beta=\frac{g(x_1^\ast,x_2^\ast,\cdots,x_n^\ast)+\sum_{j=1}^n\left.\frac{\partial g}{\partial X_j}\right|_P(\mu_{X_j^\prime}-x_j^\ast)}{\sqrt{\sum_{k=1}^n\sum_{j=1}^n\left.\frac{\partial g}{\partial X_k}\right|_P\left.\frac{\partial g}{\partial X_j}\right|_P \rho_{X_k^\prime X_j^\prime}\sigma_{X_k^\prime}\sigma_{X_j^\prime}}} \tag{C.2.2-7}
$$

<a id="eq-c-2-2-8"></a>

$$
\alpha_{X_i^\prime}=-\frac{\sum_{j=1}^n\left.\frac{\partial g}{\partial X_j}\right|_P\rho_{X_i^\prime X_j^\prime}\sigma_{X_j^\prime}}{\sqrt{\sum_{k=1}^n\sum_{j=1}^n\left.\frac{\partial g}{\partial X_k}\right|_P\left.\frac{\partial g}{\partial X_j}\right|_P \rho_{X_k^\prime X_j^\prime}\sigma_{X_k^\prime}\sigma_{X_j^\prime}}}\qquad(i=1,2,\cdots,n) \tag{C.2.2-8}
$$

式中：

$\rho_{X_i^\prime X_j^\prime}$ ——当量正态化变量 $X_i^\prime$ 与 $X_j^\prime$ 的相关系数，可近似取变量 $X_i$ 与 $X_j$ 的相关系数 $\rho_{X_i X_j}$。

<a id="c-c-3"></a>

## [C.3][p48]　可靠度校准

<a id="c-c-3-1"></a>
**[C.3.1][p48]**　本节可靠度校准方法适用于杆系结构或构件，其他结构可参照执行。

<a id="c-c-3-2"></a>
**[C.3.2][p48]**　采用可靠度方法校准按已有设计方法所设计结构或构件的可靠度水平时，所选取的结构或构件应具有代表性。

<a id="c-c-3-3"></a>
**[C.3.3][p48]**　结构可靠度校准可采用下列步骤：

**1**　确定校准范围，如选取结构物类型或结构材料形式（混凝土结构、钢结构等），根据目标可靠指标的适用范围选取代表性的结构或构件（包括构件的破坏形式）；

**2**　确定设计中基本变量的取值范围，如可变作用标准值与永久作用标准值比值的范围；

**3**　分析传统设计方法的表达式，如抗弯表达式、抗剪表达式、结构稳定验算表达式等；

**4**　计算不同结构或构件的可靠指标 $\beta_i$；

**5**　根据结构或构件在工程中的应用数量、所占比例和重要性，确定一组权重系数 $\omega_i$，并满足下式要求：

<a id="eq-c-3-2-1"></a>

$$
\sum_{i=1}^n\omega_i=1 \tag{C.3.2-1}
$$

**6**　按下式确定所校准结构或构件可靠指标的加权平均值：

<a id="eq-c-3-2-2"></a>

$$
\beta_\mathrm{ave}=\sum_{i=1}^n \omega_i\beta_i \tag{C.3.2-2}
$$

<a id="c-c-3-4"></a>
**[C.3.4][p48]**　结构或构件的目标可靠指标 $\beta_\mathrm{T}$应在[式（C.3.2-2）](#eq-c-3-2-2)可靠度校准结果的基础上经技术、经济等综合分析判断确定。

<a id="c-c-4"></a>

## [C.4][p48]　分项系数确定

<a id="c-c-4-1"></a>
**[C.4.1][p48]**　本节确定分项系数的方法适用于杆系结构或构件，其他结构可参照执行。

<a id="c-c-4-2"></a>
**[C.4.2][p48]**　结构或构件设计表达式中分项系数的确定应符合下列原则：

**1**　结构上的同种作用采用相同的作用分项系数，不同的作用采用各自的作用分项系数；

**2**　不同种类的构件采用不同的抗力分项系数，同一种构件在任何可变作用下，抗力分项系数不变；

**3**　对各种构件在不同的作用效应比下，按所选定的作用分项系数和抗力系数进行设计，使所得的可靠指标与目标可靠指标 $\beta_\mathrm{T}$具有最佳的一致性。

<a id="c-c-4-3"></a>
**[C.4.3][p49]**　结构或构件设计表达式中的分项系数可采用优化方法和设计值方法确定。并应符合下列规定：

**1**　优化方法应按下列步骤进行：

**1）**　选定代表性的结构或构件（或破坏方式）、一个永久作用和一个可变作用组成的简单组合（如桥梁自重+汽车荷载）和常用的作用效应比（可变作用效应标准值与永久作用效应标准值的比值）；

**2）**　对于安全等级为二级的结构或构件，重要性系数 $\gamma_0$ 取为1.0；

**3）**　对选定的结构或构件，确定永久作用分项系数 $\gamma_\mathrm{G}$ 和可变作用分项系数 $\gamma_\mathrm{Q}$ 下简单组合的抗力设计值；

**4）**　对于选定的结构或构件，确定抗力系数 $\gamma_\mathrm{R}$ 下简单组合的抗力标准值；

**5）**　计算选定结构或构件简单组合下的可靠指标 $\beta$；

**6）**　对选定的所有代表性结构或构件、所有 $\gamma_\mathrm{G}$ 和 $\gamma_\mathrm{Q}$ 的范围（以0.1或0.05的级差），优化确定 $\gamma_\mathrm{R}$；选定一组使按分项系数表达式设计的结构或构件的可靠指标 $\beta$ 与目标可靠指标 $\beta_\mathrm{T}$ 最接近的分项系数 $\gamma_\mathrm{G}$、$\gamma_\mathrm{Q}$ 和 $\gamma_\mathrm{R}$；

**7）**　根据以往的工程经验，对优化确定的分项系数 $\gamma_\mathrm{G}$、$\gamma_\mathrm{Q}$ 和 $\gamma_\mathrm{R}$ 进行判断，必要时进行调整；

**8）**　当永久作用起有利作用时，分项系数表达式中的永久作用取负号，根据已经选定的分项系数 $\gamma_\mathrm{Q}$ 和 $\gamma_\mathrm{R}$，通过优化确定分项系数 $\gamma_\mathrm{G}$（以0.1或0.05的级差）；

**9）**　对于安全等级为一、三级的结构或构件，以上面确定的安全等级为二级结构或构件的分项系数为基础，同样以按分项系数表达式设计的结构或构件的可靠指标 $\beta$ 与目标可靠指标 $\beta_\mathrm{T}$ 最接近为条件，优化确定结构重要性系数 $\gamma_0$。

**2**　当按设计值方法确定分项系数时，永久作用分项系数 $\gamma_\mathrm{G}$、可变作用分项系数 $\gamma_\mathrm{Q}$ 和抗力分项系数 $\gamma_\mathrm{R}$ 可分别按[式（C.4.2-1）](#eq-c-4-2-1)、[式（C.4.2-1）](#eq-c-4-2-1)和[式（C.4.2-3）](#eq-c-4-2-3)确定：

<a id="eq-c-4-2-1"></a>

$$
\gamma_\mathrm{G}=\frac{G_\mathrm{d}}{G_\mathrm{k}}=\frac{F_\mathrm{G}^{-1}[\Phi(\beta_\mathrm{T}\alpha_\mathrm{G})]}{G_\mathrm{k}} \tag{C.4.2-1}
$$

<a id="eq-c-4-2-2"></a>

$$
\gamma_{Q_i}=\frac{Q_{i\mathrm{d}}}{Q_{i\mathrm{k}}}=\frac{F_{Q_i}^{-1}[\Phi(\beta_\mathrm{T}\alpha_{Q_i})]}{Q_{i\mathrm{k}}} \tag{C.4.2-2}
$$

<a id="eq-c-4-2-3"></a>

$$
\gamma_\mathrm{R}=\frac{R_\mathrm{k}}{R_\mathrm{d}}=\frac{R_\mathrm{k}}{F_\mathrm{R}^{-1}[\Phi(\beta_\mathrm{T}\alpha_\mathrm{R})]} \tag{C.4.2-3}
$$

式中：

$G_\mathrm{d}$、$Q_{i\mathrm{d}}$、$R_\mathrm{d}$ ——分别为永久作用、可变作用和结构抗力的设计值；

$G_\mathrm{k}$、$Q_{i\mathrm{k}}$、$R_\mathrm{k}$ ——分别为永久作用、可变作用和结构抗力的标准值；

$F_\mathrm{G}^{-1}(\cdot)$、$F_{Q_i}^{-1}(\cdot)$、$F_\mathrm{R}^{-1}(\cdot)$ ——分别为永久作用、可变作用和结构抗力随机变量概率分布函数的反函数；

$\beta_\mathrm{T}$ ——目标可靠指标；

$\alpha_\mathrm{G}$、$\alpha_{Q_i}$、$\alpha_\mathrm{R}$ ——采用一次二阶矩法计算可靠指标时永久作用、可变作R用和结构抗力的敏感系数，可通过优化分析确定。

永久作用、可变作用和抗力分布服从正态分布、极值I 型分布和对数正态分布时，分项系数可分别按[式（C.4.2-4）](#eq-c-4-2-4)、[式（C.4.2-5）](#eq-c-4-2-5)、[式（C.4.2-6）](#eq-c-4-2-6)和[式（C.4.2-7）](#eq-c-4-2-7)确定：

<a id="eq-c-4-2-4"></a>

$$
\gamma_\mathrm{G}=k_\mathrm{G}(1+\alpha_\mathrm{G}\delta_\mathrm{G}\beta_\mathrm{T}) \tag{C.4.2-4}
$$

<a id="eq-c-4-2-5"></a>

$$
\gamma_{Q_1}=k_{Q_1}\left(1-0.7797\delta_{Q_1}\left\{0.5772+\ln\left[-\ln\Phi(\alpha_{Q_1}\beta_\mathrm{T})\right]\right\}\right) \tag{C.4.2-5}
$$

<a id="eq-c-4-2-6"></a>

$$
\gamma_{Q_i}=k_{Q_i}\left(1-0.7797\delta_{Q_i}\left\{0.5772+\ln\left[-\ln\left(\Phi(\alpha_{Q_i}\beta_\mathrm{T})\right)^m\right]\right\}\right) \tag{C.4.2-6}
$$

<a id="eq-c-4-2-7"></a>

$$
\gamma_\mathrm{R}=\frac{1}{k_\mathrm{R}\exp(\alpha_\mathrm{R}\delta_\mathrm{R}\beta_\mathrm{T})} \tag{C.4.2-7}
$$

式中：

$k_\mathrm{G}$、$k_{Q_1}$、$k_{Q_i}$、$k_\mathrm{R}$ ——分别为永久作用、主导可变作用、第 $i$ 个非主导可变作用和结构抗力随机变量平均值与标准值的比值；

$\delta_\mathrm{G}$、$\delta_{Q_1}$、$\delta_{Q_i}$、$\delta_\mathrm{R}$ ——分别为永久作用、主导可变作用、第 $i$ 个非主导可变作用和结构抗力随机变量的变异系数；

$m$ ——第 $i$ 个非主导可变作用随机变量设计基准期内的时段数。

---

[规范总目](../README.md) · [JTG 2120—2020 目录](README.md) · [上一章](B.md) · [下一章](wording.md)

[p46]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020200623699555118073.pdf#page=46
[p48]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020200623699555118073.pdf#page=48
[p49]: https://xxgk.mot.gov.cn/jigou/glj/202006/P020200623699555118073.pdf#page=49
