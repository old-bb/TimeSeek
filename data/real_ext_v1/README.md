# real_ext_v1 — 真实公开课外部抽测题

- 来源片段：李宏毅《机器学习/深度学习》CNN 第 9 讲（2025 版）00:07:30–00:17:30，600 s。
- 题目：24 题 = 18 正例 + 6 无答案；exact 4 / paraphrase 5 / screen 5 / mixed 4 / absent 6。
- 标注：项目组依据片段幻灯片（OCR）与 ASR 文本，事后标注目标页与时间区间；**非独立盲标、单片段**。
- 用途：只作外部抽测（`reports/real_ext_v1/`）；不参与阈值/权重选择，不计入 `test_frozen_v1`（54 题）。
- 评测：`python -m scripts.evaluate_real_ext`（`--no-latest`，不改写 `reports/latest.json`；当前 `/experiments` 仍指向 `test_frozen_v1`）。
- 文件：`questions.jsonl`（题目、题型、目标区间、target_slide、rationale、screen_terms）；`videos.json`（real_clip → video_id/rev）；`meta.json`。
- 说明：为兼容现有 loader，`questions.jsonl` 的 `split` 字段写为 `test`；它不属于官方冻结测试，请以 `run_id=real_ext_v1` 与 `reports/real_ext_v1/` 区分。
- 区间示例修正：rx16 的目标区间为 218000–256500 ms（覆盖 ASR 答案句 a94–a107，218.78–256.24 s），而不是机械按页起点 220 s 切。
