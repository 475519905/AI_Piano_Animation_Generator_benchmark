# 指标定义（v0.2.0）

> 语言：[English](METRICS.md) | **简体中文**

所有指标按独立完整演奏报告；默认不输出总分、排名或布尔合格结论（`overall_pass: null`、`overall_score: null`）。位置输入单位为**米**（`keyboard_x_right_y_away_z_up`）；`T` 为帧数，`J` 为同一均匀时钟上匹配的点/关节数。

## 1. 位置误差：区分单轴坐标 RMSE 与三维点距离

令 `d[t, j, c] = predicted[t, j, c] - reference[t, j, c]`（`c in {0, 1, 2}`）：

- `coordinate_rmse_mm = 1000 * sqrt(sum(d²) / (3 * T * J))`
- `mean_point_error_mm = 1000 * sum(norm(d[t, j, :])) / (T * J)`
- `point_distance_mm` 另报三维欧氏点距离的 `mean`、`p50`、`p95`、`max` 与样本数 `count`。

当点对应同名骨骼关节时，`mean_point_error_mm` 即冻结键盘坐标系下**未对齐**的 MPJPE（不做根节点对齐、尺度缩放或 Procrustes 对齐）。三轴各偏 `1 mm` 时，坐标 RMSE 为 `1 mm`，而三维点距离为 `sqrt(3) mm`，严禁混用名称。

多演奏汇总时：
- **Micro RMSE**：先汇总全部平方误差和与坐标总数再开方，**不是**各曲 RMSE 的加权平均。
- **Macro RMSE**：每段完整演奏的 RMSE 等权平均。

## 2. 旋转误差与最差单关节定位

四元数采用 `(x, y, z, w)` 顺序，在副本上归一化（绝不修改原输入数组）：

`theta_deg = degrees(2 * arccos(clip(|dot(q_pred, q_ref)|, 0, 1)))`

绝对点积保证 `q` 与 `-q` 等价；零或近零四元数（范数 `< 1e-12`）直接拒绝。

由于多关节合并求均值容易掩盖单个关节上的局部大角度偏差，v0.2 在提供 `rotation_ids` 时额外输出逐关节 `per_joint_p95_degrees`、`per_joint_max_degrees`，并直接标出 `worst_rotation_id`、`worst_joint_p95_degrees` 与 `worst_joint_max_degrees`。

## 3. 指法与起音时序（Onset）

手指编号：右手拇指至小指为 `0..4`，左手拇指至小指为 `5..9`。参考标签必须为 `0..9`，预测允许 `-1` 表示显式弃权。弃权计入错误分母并拉低 `prediction_coverage`，防止通过漏预测刷高准确率。

- `exact_accuracy`：相同 `event_ids` 上手指编号完全一致的比例。
- `hand_accuracy`：左右手（`label // 5`）一致的比例（弃权仍计错误）。
- `confusion_reference_rows_prediction_columns_0_to_9_then_abstain`：`10 x 11` 混淆矩阵。
- `onset_timing`：相同 `event_ids` 的 `predicted_start_s - reference_start_s`（单位 ms），报告有符号均值 `signed_mean_ms` 及绝对偏差的 `mean`、`p50`、`p95`、`max`。

不执行自动音符最近邻匹配；事件 ID 或顺序不一致直接拒绝。

## 4. 触键几何代理：参考指法绑定 vs. 无指法绑定（v0.2）

`key_bounds_m` 提供静态 `(K, 2, 3)` 或逐帧动态 `(T, K, 2, 3)` 的琴键轴对齐包围盒 `[min_xyz, max_xyz]`（米）。指尖 `(x, y, z)` 在第 `t` 帧命中目标键 `k` 需同时满足：

1. **XY 落入键面范围**：`min_x <= x <= max_x` 且 `min_y <= y <= max_y`（仅 X 对齐不算命中）；
2. **Z 贴近键顶面**：`|z - max_z| <= contact_tolerance_mm / 1000`，其中 `contact_tolerance_mm` 必须由 `metadata.json` 显式声明（合成样例中的 `2.0 mm` 仅为演示，非通用标准）。

v0.2 同时提供三类互补的触键范围测量：

- **`assigned_contact`（绑定参考指法）**：仅检查参考指定的那根手指 `(t, f_ref)` 是否命中目标键 `contact_key[t, f_ref]`，并在 XY 范围内统计指尖穿入深度 `target_key_point_penetration_mm`。
- **`any_finger_contact`（帧级无指法绑定，v0.2 新增）**：对 `(contact_mask, contact_key)` 去重得到每帧应当被按下的目标键集合 `(t, k)`，只要预测的 **10 根指尖中有任意一根**命中该键即计入 `surface_contact_ratio`，同时报告同手命中率 `same_hand_surface_contact_ratio` 与 XY 命中指尖的最小垂向误差 `xy_matched_min_vertical_error_mm`。使用合法替代指法时在 `assigned_contact` 下得分低，但在 `any_finger_contact` 下可获得公平衡量。
- **`note_event_contact`（音符时间窗无指法绑定，v0.2 新增）**：仅需参考提供 `(event_start_s, event_end_s, event_key, key_bounds_m)`，**无需任何参考指法标签或逐帧 `contact_mask`**。对包含至少一个采样帧的音符窗口 `[start, end]`，报告音符命中率 `event_hit_ratio`（窗口内至少一帧有任一指尖命中目标键）、首采样帧命中率 `onset_frame_hit_ratio`、窗口帧持续触键比 `active_window_frame_contact_ratio` 以及未落入采样点的超短音符数 `unsampled_events`。注：`event_end_s` 应反映物理释键时刻，而非延音踏板延长后的声学尾音。

以上三项均为“指尖点—琴键 AABB 顶面”几何代理，不等价于真实皮肤与琴键网格碰撞审计（`full_mesh_collision: not_measured`）。

## 5. 运动导数与持键期 Jerk

均匀帧间隔 `dt = 1 / fps`，不对原始轨迹做隐式平滑：

- `speed = norm(diff(p, n=1)) * 1000 * fps`（`mm/s`）
- `acceleration = norm(diff(p, n=2)) * 1000 * fps²`（`mm/s²`）
- `jerk = norm(diff(p, n=3)) * 1000 * fps³`（`mm/s³`）

三阶差分跨 4 个连续采样点。`held_jerk` 仅纳入该手指连续 4 帧均处于参考持键（`contact_mask == True`）的区间；不足 4 帧或无连续持键段输出 `not_measured`。按秒归一化消除了简单步长缩放，但不保证跨采样率或不同插值策略数值完全恒等；低 jerk 也可能只是手部僵硬静止。

## 6. 手指横向交叉与手掌法线朝向诊断（v0.2 新增）

- **`hand_geometry`（同手相邻手指横向 X 序交叉）**：
  在 `keyboard_x_right_y_away_z_up` 下手心朝向琴键时，解剖学从左到右（`+X`）的自然顺序为：右手 `0, 1, 2, 3, 4`（拇指至小指），左手 `9, 8, 7, 6, 5`（小指至拇指）。相邻指对 `(left_slot, right_slot)` 的横向反序交叉深度定义为 `max(0, x[left_slot] - x[right_slot]) * 1000`（`mm`）：
  - **非拇指相邻指对**（`(1,2), (2,3), (3,4), (9,8), (8,7), (7,6)`）：单独统计 `non_thumb_crossover_ratio` 与交叉深度，并在提供 `contact_mask` 时统计**两指同时持键期间**的横向反序交叉 `simultaneous_contact_non_thumb_crossover`。
  - **拇指—食指指对**（`(0,1), (6,5)`）：音阶与琶音中的穿指/跨指会产生自然交叉，单独作为描述性统计 `thumb_index_crossover_ratio` 输出，不与非拇指反序混为一谈。
- **`palm_orientation`（手背外法线倾斜角与参考偏差）**：
  当提供可选数组 `palm_normals` `(T, 2, 3)`（`[右手, 左手]` 手背向外法线）时：
  - `dorsal_tilt_from_up_degrees`：相对垂直向上 `+Z` 的夹角（`0°` 为手背水平朝上，`> 60°` 计入 `sideways_over_60_deg_ratio`，`> 90°` 计入手掌倒置比例 `inverted_over_90_deg_ratio`）。
  - `reference_angular_drift_degrees`：当参考归档也包含 `palm_normals` 时，测量预测与参考手背法线之间的夹角偏差及 `> 30°` 偏差帧比例 `drift_over_30_deg_ratio`。

## 7. 缺失、校验拒绝与汇总规则

- 缺失的可选模态统一输出 `{"status": "not_measured", "reason": ...}`，绝不伪填为 `0`。
- 时间轴/ID 不匹配、`NaN`/`Inf`、零向量/零四元数、非法键索引或不同协议元数据混池直接抛出 `ValueError`。
- `aggregate` 同时标注每项指标的 `measured_performances` 与 `missing_performances`；Micro 按分子分母累计，Macro 按完整演奏等权平均，绝不对 `p95` 等分位数取平均。
