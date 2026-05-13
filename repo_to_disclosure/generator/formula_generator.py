"""Domain formula snippets for technical disclosure drafts."""

from __future__ import annotations

from repo_to_disclosure.models import Candidate, ScanBundle


TCP_TOKENS = (
    "tcp",
    "tool center",
    "flange",
    "probe",
    "drill",
    "robot",
    "needle",
    "puncture",
    "工具中心点",
    "法兰",
    "探针",
    "钻头",
    "穿刺",
    "机器人",
    "末端",
    "标定",
)


FIDUCIAL_MARKER_TOKENS = (
    "steel ball",
    "reference_marker_points",
    "image_marker_points",
    "metal ball",
    "fiducial",
    "marker",
    "bead",
    "image registration",
    "imageregistration",
    "landmark",
    "vtkconnectivityfilter",
    "vtklandmarktransform",
    "surface registration",
    "fit_sphere",
    "sortpointsetbasedongeometry",
    "reference_to_image",
    "marker to image",
    "ct marker",
    "金属球",
    "钢球",
    "标记物",
    "影像配准",
    "图像配准",
    "点集配准",
    "球心",
    "刚体配准",
)

POSE_PLANNING_TOKENS = (
    "optimal pose",
    "precompute",
    "pose planning",
    "trajectory",
    "reachable",
    "collision",
    "最优位姿",
    "预计算",
    "路径规划",
)

DRR_MPR_TOKENS = (
    "drr",
    "mpr",
    "projection",
    "ray",
    "slice",
    "volume rendering",
    "implant display",
    "二维投影",
    "切面",
)

RESPIRATION_TOKENS = (
    "breath",
    "respiration",
    "phase",
    "monitor",
    "呼吸",
    "相位",
    "多点监测",
)

GENERAL_REGISTRATION_TOKENS = (
    "registration",
    "calibration",
    "navigation",
    "tracking",
    "handeye",
    "hand eye",
    "icp",
    "landmark",
    "配准",
    "标定",
    "导航",
    "跟踪",
)


def is_tcp_calibration_context(scan: ScanBundle, candidate: Candidate) -> bool:
    text = " ".join(
        [
            candidate.title_zh,
            candidate.title_en,
            candidate.technical_problem,
            candidate.technical_solution,
            scan.module,
            *[item.path for item in scan.files[:30]],
            *[item.excerpt for item in scan.files[:12]],
        ]
    ).lower()
    strong_anchors = (
        "tcp",
        "tool center",
        "flange",
        "settcptoflange",
        "flangetotcp",
        "工具中心",
        "法兰",
    )
    weak_tool_terms = ("probe", "drill", "needle", "instrument", "tool", "探针", "钻头", "穿刺针", "器械")
    calibration_terms = ("calibration", "calibrate", "标定", "校准")
    return any(token in text for token in strong_anchors) or (
        any(token in text for token in weak_tool_terms) and any(token in text for token in calibration_terms)
    )


def is_fiducial_registration_context(scan: ScanBundle, candidate: Candidate) -> bool:
    text = " ".join(
        [
            candidate.title_zh,
            candidate.title_en,
            candidate.technical_problem,
            candidate.technical_solution,
            scan.module,
            *[item.path for item in scan.files[:40]],
            *[item.excerpt for item in scan.files[:20]],
        ]
    ).lower()
    return any(token in text for token in FIDUCIAL_MARKER_TOKENS)


def _context_text(scan: ScanBundle, candidate: Candidate) -> str:
    return " ".join(
        [
            candidate.title_zh,
            candidate.title_en,
            candidate.technical_problem,
            candidate.technical_solution,
            scan.module,
            *[item.path for item in scan.files[:50]],
            *[item.excerpt for item in scan.files[:24]],
        ]
    ).lower()


def _contains_any(scan: ScanBundle, candidate: Candidate, tokens: tuple[str, ...]) -> bool:
    text = _context_text(scan, candidate)
    return any(token.lower() in text for token in tokens)


def render_general_registration_formula_section() -> str:
    return r"""
### 坐标系、配准和误差评价公式

对于手术导航、机器人标定和医学影像配准类方案，通常可先定义以下通用坐标系：

- \(C_{Img}\)：医学影像坐标系。
- \(C_{Patient}\)：目标对象或外部参考架坐标系。
- \(C_{Cam}\)：光学跟踪相机坐标系。
- \(C_{Robot}\)：机器人基座坐标系。
- \(C_{Tool}\)：器械或末端执行器坐标系。

任意两个坐标系之间的齐次变换记为：

$$
{}^{A}T_{B}=
\begin{bmatrix}
{}^{A}R_{B} & {}^{A}t_{B}\\
0\ 0\ 0 & 1
\end{bmatrix}
$$

点 \(p^B=[x,y,z,1]^T\) 从坐标系 \(B\) 转换到坐标系 \(A\) 时满足：

$$
p^A={}^AT_B p^B
$$

若导航链路包含相机、外部参考架和影像配准矩阵，则器械点可通过链式变换映射到影像空间：

$$
p^{Img}
=
\left({}^{Patient}T_{Img}\right)^{-1}
\left({}^{Cam}T_{Patient}\right)^{-1}
{}^{Cam}T_{Tool}
p^{Tool}
$$

对于点集刚体配准，设源点集为 \(P=\{p_i\}_{i=1}^{n}\)，目标点集为 \(Q=\{q_i\}_{i=1}^{n}\)，则求解：

$$
(R^*,t^*)=\arg\min_{R\in SO(3),t}
\sum_{i=1}^{n}\|Rp_i+t-q_i\|_2^2
$$

配准误差可表示为：

$$
e_i=\|R^*p_i+t^*-q_i\|_2,\quad
E_{avg}=\frac{1}{n}\sum_i e_i,\quad
E_{max}=\max_i e_i
$$

当 \(E_{avg}\) 和 \(E_{max}\) 均小于预设阈值时，可认为该配准结果满足导航使用要求；否则提示重新采集、重新筛选标记点或重新标定。"""


def render_pose_planning_formula_section() -> str:
    return r"""
### 位姿预计算与约束优化公式

设穿刺目标点为 \(p_t\)，入针方向为 \(\hat{d}\)，机器人末端候选位姿集合为：

$$
\mathcal{X}=\{X_1,X_2,\ldots,X_N\},\quad X_i=(R_i,t_i)
$$

对于每个候选位姿，可构建综合代价函数：

$$
J(X_i)=
w_1E_{path}(X_i)
+w_2E_{angle}(X_i)
+w_3E_{collision}(X_i)
+w_4E_{reach}(X_i)
+w_5E_{margin}(X_i)
$$

其中 \(E_{path}\) 表示末端轴线与规划穿刺路径的偏差，\(E_{angle}\) 表示姿态角偏差，\(E_{collision}\) 表示与患者、床体或器械的碰撞风险，\(E_{reach}\) 表示机器人关节可达性代价，\(E_{margin}\) 表示操作空间裕度代价。最优末端位姿为：

$$
X^*=\arg\min_{X_i\in\mathcal{X}}J(X_i),
\quad
\text{s.t. } d_{min}(X_i)>\delta,\ X_i\in\mathcal{W}_{robot}
$$

其中 \(\delta\) 为安全距离阈值，\(\mathcal{W}_{robot}\) 为机器人可达工作空间。"""


def render_drr_mpr_formula_section() -> str:
    return r"""
### 三维体数据投影与切面重采样公式

设三维医学影像体数据为 \(V(x,y,z)\)，观察坐标系到影像坐标系的变换为 \({}^{Img}T_{View}\)。对于二维显示平面上的像素 \(u=(u,v)\)，其对应射线可表示为：

$$
r(s)=o+s\hat{d},\quad s\in[s_0,s_1]
$$

其中 \(o\) 为射线起点，\(\hat{d}\) 为单位方向向量。DRR 或体绘制投影强度可由沿射线的积分或离散采样累积得到：

$$
I(u)=\sum_{k=0}^{K} \alpha_k V(r(s_k))\Delta s
$$

对于 MPR 切面显示，设切面原点为 \(o_p\)，两个正交方向为 \(\hat{e}_1,\hat{e}_2\)，则切面像素对应的三维采样点为：

$$
p(u,v)=o_p+u\hat{e}_1+v\hat{e}_2
$$

通过插值函数 \(\mathcal{I}\) 得到切面灰度：

$$
I_{MPR}(u,v)=\mathcal{I}(V,p(u,v))
$$

当假体或器械模型需要叠加显示时，可将模型点 \(p^{Model}\) 通过规划变换映射到影像或显示坐标系：

$$
p^{Img}={} ^{Img}T_{Model}p^{Model}
$$

并结合深度排序或遮挡判断生成更清晰的二维显示结果。"""


def render_respiration_formula_section() -> str:
    return r"""
### 多点呼吸相位信号融合公式

设第 \(i\) 个监测点在时刻 \(t\) 的位移或位置变化为 \(s_i(t)\)，经过去噪和基线校正后得到：

$$
\tilde{s}_i(t)=s_i(t)-\operatorname{baseline}(s_i)
$$

多个监测点可按权重融合为呼吸状态信号：

$$
S(t)=\sum_{i=1}^{m} w_i\tilde{s}_i(t),
\quad
\sum_{i=1}^{m}w_i=1
$$

若采用峰谷归一化方式，则呼吸相位可近似表示为：

$$
\phi(t)=2\pi\cdot
\frac{S(t)-S_{min}}{S_{max}-S_{min}}
$$

当相位处于预设门控窗口 \([\phi_a,\phi_b]\) 内时，系统允许执行穿刺、采图或导航更新：

$$
G(t)=
\begin{cases}
1,& \phi(t)\in[\phi_a,\phi_b]\\
0,& \text{otherwise}
\end{cases}
$$

由此可降低呼吸运动对肺穿刺目标定位和路径执行稳定性的影响。"""


def render_fiducial_registration_formula_section() -> str:
    return r"""
### 坐标系及计算公式

为便于工程复核，本方案可采用如下坐标系记号：

- \(C_{Img}\)：术前或术中 CT/CBCT 影像坐标系。
- \(C_{Ref}\)：固定于目标对象或外部标记架的参考坐标系。
- \(C_{Cam}\)：光学定位相机坐标系。
- \(C_{Std}\)：标记物设计坐标系或由测量设备给出的金属球标准点集坐标系。
- \(C_{Probe}\)：术中探针或穿刺工具坐标系。

齐次变换矩阵定义为：

$$
{}^{A}T_{B}=
\begin{bmatrix}
{}^{A}R_{B} & {}^{A}t_{B}\\
0\ 0\ 0 & 1
\end{bmatrix}
$$

其中，\({}^{A}R_{B}\) 为坐标系 \(B\) 到坐标系 \(A\) 的旋转矩阵，\({}^{A}t_{B}\) 为平移向量。标记球影像配准的目标是由影像中提取的标记球球心集合与标准标记球球心集合求得：

$$
{}^{Ref}T_{Img}
=
\begin{bmatrix}
R & t\\
0\ 0\ 0 & 1
\end{bmatrix}
$$

设 CT/CBCT 影像灰度为 \(I(v)\)，体素点 \(v=(x,y,z)^T\)。在阈值搜索阶段，可按照最大灰度和最小灰度构造候选阈值：

$$
\tau_k = I_{\max} - \frac{k}{K}(I_{\max}-I_{\min}),\quad k=0,1,\ldots,K
$$

并提取高密度候选区域：

$$
\Omega_k=\{v\mid I(v)\ge \tau_k\}
$$

对 \(\Omega_k\) 执行三维连通域分割，得到候选区域 \(\{S_m\}\)。为排除噪声、骨性高密度区域或过大金属伪影，可用面片数或体素数约束筛选候选金属球：

$$
N_{\min}<|S_m|<N_{\max}
$$

对于每个候选连通域 \(S_m\)，采样其表面点 \(q_j=(x_j,y_j,z_j)^T\)，用球面最小二乘拟合估计球心。球面方程为：

$$
(x-a)^2+(y-b)^2+(z-c)^2=r^2
$$

展开后可写成线性最小二乘形式：

$$
A\theta=b,\quad
A_j=[x_j,\ y_j,\ z_j,\ 1],\quad
b_j=x_j^2+y_j^2+z_j^2
$$

$$
\theta=(A^TA)^{-1}A^Tb
$$

若 \(\theta=[\theta_1,\theta_2,\theta_3,\theta_4]^T\)，则候选金属球球心和半径为：

$$
c_m=
\left[
\frac{\theta_1}{2},
\frac{\theta_2}{2},
\frac{\theta_3}{2}
\right]^T,\quad
r_m=\sqrt{\theta_4+\|c_m\|_2^2}
$$

设标准点集为 \(P^{Std}=\{p_i^{Std}\}_{i=1}^{n}\)，影像中提取的球心点集为 \(P^{Img}=\{p_j^{Img}\}_{j=1}^{m}\)。为了利用金属球空间几何关系完成筛选和编号，可为每个标准球心构造距离指纹：

$$
\phi_i^{Std}=\operatorname{sort}\left(
\{\|p_i^{Std}-p_l^{Std}\|_2\mid l\ne i\}
\right)
$$

影像候选球心同理：

$$
\phi_j^{Img}=\operatorname{sort}\left(
\{\|p_j^{Img}-p_l^{Img}\|_2\mid l\ne j\}
\right)
$$

当候选球心与标准球心的邻域距离满足：

$$
\left|\phi_{j,s}^{Img}-\phi_{i,s}^{Std}\right|<\varepsilon,\quad s=1,\ldots,M
$$

且满足的邻居数量不小于预设数量时，将该候选点保留为有效金属球中心。为去除重复球心，可采用：

$$
\min_{u\ne v}\|p_u^{Img}-p_v^{Img}\|_2>\delta
$$

作为唯一性条件。

在点集编号仍存在歧义时，可对候选排列 \(\pi\) 进行配准误差搜索，选择使平均误差和最大误差之和最小的点序：

$$
\pi^*
=
\arg\min_{\pi}
\left(E_{avg}(\pi)+E_{max}(\pi)\right)
$$

配准采用刚体点集配准，求解旋转 \(R\) 和平移 \(t\)：

$$
(R^*,t^*)=
\arg\min_{R\in SO(3),t}
\sum_{i=1}^{n}
\left\|
R p_{\pi^*(i)}^{Img}+t-p_i^{Std}
\right\|_2^2
$$

可通过质心消去平移：

$$
\bar{p}^{Img}=\frac{1}{n}\sum_i p_{\pi^*(i)}^{Img},\quad
\bar{p}^{Std}=\frac{1}{n}\sum_i p_i^{Std}
$$

$$
\tilde{p}_i^{Img}=p_{\pi^*(i)}^{Img}-\bar{p}^{Img},\quad
\tilde{p}_i^{Std}=p_i^{Std}-\bar{p}^{Std}
$$

构造协方差矩阵并进行奇异值分解：

$$
H=\sum_i \tilde{p}_i^{Img}(\tilde{p}_i^{Std})^T,\quad
H=U\Sigma V^T
$$

则刚体旋转和平移可表示为：

$$
R=V
\begin{bmatrix}
1&0&0\\
0&1&0\\
0&0&\det(VU^T)
\end{bmatrix}
U^T,\quad
t=\bar{p}^{Std}-R\bar{p}^{Img}
$$

由此获得影像坐标系到外部参考架坐标系的变换：

$$
{}^{Ref}T_{Img}
=
\begin{bmatrix}
R&t\\
0\ 0\ 0&1
\end{bmatrix}
$$

如需将导航相机下的探针或穿刺针位姿显示到影像空间，可使用链式变换：

$$
{}^{Img}T_{Probe}
=
\left({}^{Ref}T_{Img}\right)^{-1}
\cdot
\left({}^{Cam}T_{Ref}\right)^{-1}
\cdot
{}^{Cam}T_{Probe}
$$

配准质量可由每个金属球的残差、平均误差和最大误差评价：

$$
e_i=\left\|R p_{\pi^*(i)}^{Img}+t-p_i^{Std}\right\|_2
$$

$$
E_{avg}=\frac{1}{n}\sum_{i=1}^{n}e_i,\quad
E_{max}=\max_i e_i
$$

当 \(E_{avg}\) 和 \(E_{max}\) 均小于预设阈值时，认为本次标记球影像配准结果可用于介入路径导航；否则提示重新提取标记球或复核点集编号。
"""


def render_tcp_formula_section() -> str:
    return r"""
### 坐标系及计算公式

为便于发明人和代理人复核，本方案采用如下坐标系记号：

- \(C_{Cam}\)：光学定位相机坐标系。
- \(C_{BaseRF}\)：机器人基座参考架坐标系。
- \(C_{Base}\)：机器人基座坐标系。
- \(C_{Flange}\)：机器人法兰坐标系。
- \(C_{EndRF}\)：机器人末端参考架坐标系。
- \(C_{TCP}\)：工具中心点坐标系。

齐次变换矩阵记为：

$$
{}^{A}T_{B} =
\begin{bmatrix}
{}^{A}R_{B} & {}^{A}t_{B} \\
0\ 0\ 0 & 1
\end{bmatrix}
$$

其中，\({}^{A}R_{B}\) 为坐标系 \(B\) 到坐标系 \(A\) 的旋转矩阵，\({}^{A}t_{B}\) 为平移向量。

在基于末端参考架与工具几何偏移的实施例中，法兰到 TCP 的变换可表示为：

$$
{}^{Flange}T_{TCP}
=
{}^{Flange}T_{EndRF}
\cdot
{}^{EndRF}T_{TCP}
$$

其中，\({}^{Flange}T_{EndRF}\) 来自机器人末端参考架配准结果，\({}^{EndRF}T_{TCP}\) 由工具模型或工具尖端偏移构造：

$$
{}^{EndRF}T_{TCP} =
\begin{bmatrix}
I_{3\times3} & p_{TCP}^{EndRF} \\
0\ 0\ 0 & 1
\end{bmatrix}
$$

在基于探针尖端反算的实施例中，先建立相机坐标系到法兰坐标系的变换：

$$
{}^{Flange}T_{Cam}
=
\left(
{}^{Cam}T_{BaseRF}
\cdot
{}^{BaseRF}T_{Base}
\cdot
{}^{Base}T_{Flange}
\right)^{-1}
$$

若探针尖端在相机坐标系下的位置为：

$$
p_{Probe}^{Cam}=[x_c,\ y_c,\ z_c,\ 1]^T
$$

则其在法兰坐标系下的位置为：

$$
p_{TCP}^{Flange}
=
{}^{Flange}T_{Cam}
\cdot
p_{Probe}^{Cam}
$$

据此构造新的法兰到 TCP 变换：

$$
{}^{Flange}T_{TCP}
=
\begin{bmatrix}
I_{3\times3} & p_{TCP}^{Flange} \\
0\ 0\ 0 & 1
\end{bmatrix}
$$

当采用两点或多点辅助确定 TCP 方向时，可令两个标定点在法兰坐标系下分别为：

$$
P_1^{Flange}=(x_1,y_1,z_1)^T,\quad
P_2^{Flange}=(x_2,y_2,z_2)^T
$$

则 TCP 坐标系的一个方向轴可由单位向量表示：

$$
\hat{x}_{TCP}
=
\frac{P_2^{Flange}-P_1^{Flange}}
{\left\|P_2^{Flange}-P_1^{Flange}\right\|}
$$

结合法兰坐标系参考轴 \(\hat{z}_{Flange}\)，可通过叉乘构造其余正交轴：

$$
\hat{z}_{TCP}
=
\frac{\hat{z}_{Flange}\times\hat{x}_{TCP}}
{\left\|\hat{z}_{Flange}\times\hat{x}_{TCP}\right\|},
\qquad
\hat{y}_{TCP}
=
\hat{x}_{TCP}\times\hat{z}_{TCP}
$$

旋转矩阵可由三个单位轴向量组成：

$$
{}^{Flange}R_{TCP}
=
\begin{bmatrix}
| & | & | \\
\hat{x}_{TCP} & \hat{y}_{TCP} & \hat{z}_{TCP} \\
| & | & |
\end{bmatrix}
$$

写入机器人前，可用导航测量尖端与机器人 TCP 计算尖端之间的距离作为验证误差：

$$
e_{TCP}
=
\left\|
p_{TCP}^{Nav}
-
p_{TCP}^{Robot}
\right\|_2
$$

当 \(e_{TCP}\) 小于预设阈值时，认为该次 TCP 标定结果满足使用要求；否则提示重新采集或重新标定。
"""


def render_formula_section(scan: ScanBundle, candidate: Candidate) -> str:
    if is_tcp_calibration_context(scan, candidate):
        return render_tcp_formula_section().strip()
    if is_fiducial_registration_context(scan, candidate):
        return render_fiducial_registration_formula_section().strip()
    sections: list[str] = []
    if _contains_any(scan, candidate, POSE_PLANNING_TOKENS):
        sections.append(render_pose_planning_formula_section().strip())
    if _contains_any(scan, candidate, DRR_MPR_TOKENS):
        sections.append(render_drr_mpr_formula_section().strip())
    if _contains_any(scan, candidate, RESPIRATION_TOKENS):
        sections.append(render_respiration_formula_section().strip())
    if _contains_any(scan, candidate, GENERAL_REGISTRATION_TOKENS):
        sections.append(render_general_registration_formula_section().strip())
    if sections:
        return "\n\n".join(sections)
    return ""
