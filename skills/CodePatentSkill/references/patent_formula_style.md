# 公式化专利交底写法

适用于机器人 TCP 标定、手眼标定、图像导航、空间配准、位姿预计算和误差验证类技术交底。

## 基本要求

- 先定义坐标系和符号，再写技术步骤。
- 至少给出待求未知量，例如 `法兰到 TCP 的变换矩阵`。
- 使用齐次变换矩阵、矩阵级联、矩阵求逆、三维点变换等公式表达核心算法。
- 如果涉及工具方向，给出单位向量、叉乘构造正交坐标轴和旋转矩阵的公式。
- 如果涉及验证，给出误差度量公式，例如两点欧氏距离、平面距离或角度误差。

## TCP 标定常用公式

坐标系：

- `C_Cam`：光学定位相机坐标系。
- `C_BaseRF`：机器人基座参考架坐标系。
- `C_Base`：机器人基座坐标系。
- `C_Flange`：机器人法兰坐标系。
- `C_EndRF`：末端参考架坐标系。
- `C_TCP`：工具中心点坐标系。

待求未知量通常为：

```text
{}^{Flange}T_{TCP}
```

齐次变换矩阵：

```text
{}^{A}T_{B} = [[{}^{A}R_B, {}^{A}t_B], [0 0 0, 1]]
```

基于末端参考架和工具偏移：

```text
{}^{Flange}T_{TCP} = {}^{Flange}T_{EndRF} · {}^{EndRF}T_{TCP}
```

基于探针尖端反算：

```text
{}^{Flange}T_{Cam} = ({}^{Cam}T_{BaseRF} · {}^{BaseRF}T_{Base} · {}^{Base}T_{Flange})^{-1}
p_{TCP}^{Flange} = {}^{Flange}T_{Cam} · p_{Probe}^{Cam}
```

误差验证：

```text
e_TCP = ||p_TCP^Nav - p_TCP^Robot||_2
```

## 标记球影像配准常用公式

坐标系：

- `C_Img`：CT/CBCT 影像坐标系。
- `C_Ref`：目标对象或外部标记架参考坐标系。
- `C_Cam`：光学定位相机坐标系。
- `C_Std`：金属球标准点集坐标系。

阈值搜索：

```text
tau_k = I_max - k / K * (I_max - I_min)
Omega_k = {v | I(v) >= tau_k}
```

球心拟合：

```text
(x-a)^2 + (y-b)^2 + (z-c)^2 = r^2
A_j = [x_j, y_j, z_j, 1]
b_j = x_j^2 + y_j^2 + z_j^2
theta = (A^T A)^-1 A^T b
c = [theta_1/2, theta_2/2, theta_3/2]^T
```

距离指纹匹配：

```text
phi_i = sort({ ||p_i - p_l||_2 | l != i })
|phi_img - phi_std| < epsilon
```

刚体点集配准：

```text
(R,t) = argmin sum_i || R p_img_i + t - p_std_i ||_2^2
T_Ref_Img = [[R, t], [0 0 0, 1]]
e_i = || R p_img_i + t - p_std_i ||_2
E_avg = mean(e_i), E_max = max(e_i)
```
