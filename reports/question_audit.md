# TimeSeek 题目标注核查（由真实 ASR/OCR/索引自动生成）

- questions: `D:\深度学习实践期末\TimeSeek\data\questions.jsonl` (54 questions)
- videos: `D:\深度学习实践期末\TimeSeek\data\videos.json`
- config_hash: `9381f982d2a9bddb`
- 说明：以下为**标注核查**（事实核对），不是正式测试结果；命中诊断不应用阈值。


## q01 · demo · dev · screen

- **query**: Early Stopping
- screen_terms（应只出现在画面、不出现在 ASR）: ['Early Stopping']
- **intervals_ms**: [[45000, 65000]]  (target_slide: 3)
- ASR in interval: 请记下这项方法的英文名和参数。
- OCR in interval: 训练曲线 / 训练误差还在下降 / ·换一批样本后，误差却升高了 / ·模型可能记住了训练样本 / ·过拟合：训练误差降，验证误差先降后升 / 早停EarlyStopping，耐心值5 / 早停EarlyStopping / 耐心值5：连续5轮没有改善就停下来 / 保留验证表现最好的那个版本 / ，请记下这项方法的英文名和参数
- raw diagnostics: **keyword** top=46.0s score=0.194 hit1=Y hit3=Y err=0ms ; **asr** top=45.4s score=0.323 hit1=Y hit3=Y err=0ms ; **ocr** top=46.0s score=0.521 hit1=Y hit3=Y err=0ms ; **fusion** top=48.0s score=0.521 hit1=Y hit3=Y err=0ms
- rationale: 仅出现在第 3 页幻灯片（标题与要点）；口播只说“请记下这项方法的英文名和参数”，未念出 Early Stopping。沿用交接包 q01。

## q02 · demo · dev · paraphrase

- **query**: 为什么训练效果变好，换一批数据反而差了
- **intervals_ms**: [[20000, 45000]]  (target_slide: 2)
- ASR in interval: 训练误差还在下降,可怀一批样本后,误差却升高了。 模型可能记住了训练样本。
- OCR in interval: 训练曲线 / 训练误差还在下降 / ·换一批样本后，误差却升高了 / ·模型可能记住了训练样本 / ·过拟合：训练误差降，验证误差先降后升
- raw diagnostics: **keyword** top=0.1s score=0.065 hit1=N hit3=Y err=19920ms ; **asr** top=20.4s score=0.671 hit1=Y hit3=Y err=0ms ; **ocr** top=20.0s score=0.662 hit1=Y hit3=Y err=0ms ; **fusion** top=20.4s score=0.669 hit1=Y hit3=Y err=0ms
- rationale: 改述第 2 页口播“训练误差还在下降，可换一批样本后误差却升高了”，指向过拟合现象；与口播不逐字相同。沿用交接包 q02。

## q03 · demo · dev · exact

- **query**: 一批样本留出来，不参与训练
- **intervals_ms**: [[0, 20000]]  (target_slide: 1)
- ASR in interval: 我们把一批样本留出来,不参与训练,用它检查模型在新数据上的表现。
- OCR in interval: 模型评估 / 留出一批样本，不参与训练 / 用它检查模型在新数据上的表现 / ，看的是没见过的数据，而不是训练分数 / 自制课件·合成语音·非真实课堂
- raw diagnostics: **keyword** top=0.1s score=0.387 hit1=Y hit3=Y err=0ms ; **asr** top=0.1s score=0.738 hit1=Y hit3=Y err=0ms ; **ocr** top=0.0s score=0.623 hit1=Y hit3=Y err=0ms ; **fusion** top=0.1s score=0.715 hit1=Y hit3=Y err=0ms
- rationale: 第 1 页口播原句片段（“我们把一批样本留出来，不参与训练”）。沿用交接包 q03。

## q04 · demo · dev · screen

- **query**: 哪一页显示耐心值 5
- screen_terms（应只出现在画面、不出现在 ASR）: ['耐心值', '5']
- **intervals_ms**: [[45000, 65000]]  (target_slide: 3)
- ASR in interval: 请记下这项方法的英文名和参数。
- OCR in interval: 训练曲线 / 训练误差还在下降 / ·换一批样本后，误差却升高了 / ·模型可能记住了训练样本 / ·过拟合：训练误差降，验证误差先降后升 / 早停EarlyStopping，耐心值5 / 早停EarlyStopping / 耐心值5：连续5轮没有改善就停下来 / 保留验证表现最好的那个版本 / ，请记下这项方法的英文名和参数
- raw diagnostics: **keyword** top=46.0s score=0.045 hit1=Y hit3=Y err=0ms ; **asr** top=65.4s score=0.382 hit1=N hit3=N err=390ms ; **ocr** top=46.0s score=0.542 hit1=Y hit3=Y err=0ms ; **fusion** top=48.0s score=0.542 hit1=Y hit3=Y err=0ms
- rationale: “耐心值 5”只在第 3 页幻灯片出现；口播没有“耐心值”，也没有念出数字 5。沿用交接包 q04。

## q05 · demo · dev · mixed

- **query**: 在哪里提示记下早停方法的英文名称和参数
- **intervals_ms**: [[45000, 65000]]  (target_slide: 3)
- ASR in interval: 请记下这项方法的英文名和参数。
- OCR in interval: 训练曲线 / 训练误差还在下降 / ·换一批样本后，误差却升高了 / ·模型可能记住了训练样本 / ·过拟合：训练误差降，验证误差先降后升 / 早停EarlyStopping，耐心值5 / 早停EarlyStopping / 耐心值5：连续5轮没有改善就停下来 / 保留验证表现最好的那个版本 / ，请记下这项方法的英文名和参数
- raw diagnostics: **keyword** top=45.4s score=0.333 hit1=Y hit3=Y err=0ms ; **asr** top=45.4s score=0.626 hit1=Y hit3=Y err=0ms ; **ocr** top=46.0s score=0.640 hit1=Y hit3=Y err=0ms ; **fusion** top=48.0s score=0.640 hit1=Y hit3=Y err=0ms
- rationale: 口播“请记下这项方法的英文名和参数” + 幻灯片“早停 Early Stopping”；需结合两路上下文。沿用交接包 q05。

## q06 · demo · dev · paraphrase

- **query**: 模型没再提升时应该保留哪一版
- **intervals_ms**: [[65000, 90000]]  (target_slide: 4)
- ASR in interval: 连续几轮没有改善时,保留验证表现最好的那个版本,最后再做一次独立测试。
- OCR in interval: 早停EarlyStopping，耐心值5 / 早停EarlyStopping / 耐心值5：连续5轮没有改善就停下来 / 保留验证表现最好的那个版本 / ，请记下这项方法的英文名和参数 / 操作回顾 / 连续几轮没有改善时，保留验证表现最好的版本 / 最后再做一次独立测试 / 早停：用验证集决定什么时候停下 / 测试集只用于最终评估
- raw diagnostics: **keyword** top=25.5s score=0.043 hit1=N hit3=Y err=39540ms ; **asr** top=0.1s score=0.617 hit1=N hit3=Y err=64920ms ; **ocr** top=0.0s score=0.620 hit1=N hit3=Y err=65000ms ; **fusion** top=6.0s score=0.620 hit1=N hit3=Y err=59000ms
- rationale: 改述第 4 页口播“保留验证表现最好的那个版本”。沿用交接包 q06。

## q07 · demo · dev · absent

- **query**: 校园停车费是多少
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** empty ; **asr** top=20.4s score=0.306 (no-answer) | top3 scores 0.306,0.271,0.260 ; **ocr** top=46.0s score=0.371 (no-answer) | top3 scores 0.371,0.325,0.301 ; **fusion** top=48.0s score=0.371 (no-answer) | top3 scores 0.371,0.325,0.305
- rationale: 片中没有任何停车收费信息，且不使用片中术语。沿用交接包 q07。

## q08 · demo · dev · absent

- **query**: 期末考场安排在哪栋教学楼
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** empty ; **asr** top=65.4s score=0.327 (no-answer) | top3 scores 0.327,0.300,0.283 ; **ocr** top=66.0s score=0.331 (no-answer) | top3 scores 0.331,0.303,0.295 ; **fusion** top=72.0s score=0.331 (no-answer) | top3 scores 0.331,0.303,0.299
- rationale: 片中没有任何考试安排信息，且不使用片中术语。沿用交接包 q08。

## lm01 · lecture_main · dev · exact

- **query**: 训练误差持续下降，而验证误差先降后升
- **intervals_ms**: [[96840, 144880]]  (target_slide: 3)
- ASR in interval: 接下来看两种常见的问题 切你和是指模型连训练级都学不好 训练误差和验证误差都很高 通常说明,模型太简单,或者特征不够 过你和恰好相反,模型在训练集上表现非常好 误差还在一直下降 可是换一批没见过的数据,误差却升高了 这说明,模型把训练样本里的噪声和偶然细节也背了下来 而没有抓住真正通用的规律 我们可以把数据里的规律分成信号和噪声 模型容量越大,训练数据越少,就越容易把噪声当成信号。 判断过你和的一个直观信号,就是训练误差持续下降,而验证误差先降后升。
- OCR in interval: 训练集、验证集与测试集 / ·训练集：学习参数，通过梯度更新权重 / 验证集：选模型、调超参数，不更新权重 / ）测试集：留到最后，只做一次独立检验 / 常见比例6：2：2；数据少时可用交叉验证 / ，划分先打乱，并保持各类别比例一致 / 欠拟合与过拟合 / ·欠拟合：训练集和验证集都差，模型太简单 / ·过拟合：训练集很好，验证集却变差 / ，过拟合的本质：记住了噪声，没有抓住规律 / 信号VS噪声：容量越大、数据越少，越易过拟合 / ·信号：训练误差继续降，验证误差先降后升
- raw diagnostics: **keyword** top=136.4s score=0.500 hit1=Y hit3=Y err=0ms ; **asr** top=136.4s score=0.750 hit1=Y hit3=Y err=0ms ; **ocr** top=198.0s score=0.551 hit1=N hit3=N err=53120ms ; **fusion** top=136.4s score=0.709 hit1=Y hit3=Y err=0ms
- rationale: 第 3 页口播原句片段，直接描述过拟合的直观信号。

## lm02 · lecture_main · dev · exact

- **query**: 验证损失连续若干轮都没有再下降
- **intervals_ms**: [[247600, 290400]]  (target_slide: 6)
- ASR in interval: 接下来介绍一个非常实用的技巧 早停 他的想法很朴素 训练过程中一直盯着验证极上的损失 如果验证损失,连续若干轮都没有再下降 说明模型很可能已经开始过你和了 这时候就不要再等 直接把训练停下来 屏幕上给出了这种方法对应的英文名 还有容忍轮数的设置 也就是连续多少轮没有进步 才允许停止 这个数值大家一定要记下来 停下之后 我们取验证表现最好的那一版权重作为最终模型,而不是最后一轮的结果。 这样既省了训练时间,也避免了模型在训练极上越悲越熟。
- OCR in interval: 学习曲线与训练曲线诊断 / ，每轮记录训练损失与验证损失，画在同一张图上 / 两条曲线都高、彼此接近→欠拟合 / ·训练损失低、验证损失高且差距拉大→过拟合 / 验证损失回升的位置→保存最优模型或早停 / 曲线还能提示：学习率是否合适、轮数够不够 / 早停法：什么时候停下来 / 早停EarlyStopping / 监控验证集损失：连续多轮不改善就提前停止 / patience = 5 / 耐心值5：容忍5轮没有进步 / 保存验证表现最好的那一版权重，而不是最后一轮
- raw diagnostics: **keyword** top=256.8s score=0.722 hit1=Y hit3=Y err=0ms ; **asr** top=256.8s score=0.886 hit1=Y hit3=Y err=0ms ; **ocr** top=198.0s score=0.550 hit1=N hit3=Y err=49600ms ; **fusion** top=256.8s score=0.816 hit1=Y hit3=Y err=0ms
- rationale: 第 6 页口播原句片段，描述早停的触发条件。
- **FLAGS**: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.93），请核对 ASR 转写误差或改 query

## lm03 · lecture_main · dev · exact

- **query**: 测试集只能用一次
- **intervals_ms**: [[696600, 757000]]  (target_slide: 14)
- ASR in interval: 最后,我们来做一个总结。 这一节的主线很简单,训练模型只是第一步,更重要的是知道它在新数据上行不行。 我们在训练集上你和参数,在验证集上做各种选择。 比如网络多大,学习率多少,政责化多强,最后才用测试集做一次独立的检验。 这里最容易犯的错误,就是反复拿测试及来调参,然后把那个偏高的分数当成真实水平。 记住,测试极只能用一次,验证极材,是用来调餐的。 另一个一错点是,一看到效果不好,就忙目加政则化。 应该先看曲线,判断是欠你和还是过你和,再决定是增加容量,还是加约数,加数据。 早停、政则化,随即失活,数据增强,规议化,学习绿调度,这些都是围绕同一个目标,让模型学到可迁移的规 律。 而不是記住訓練樣本
- OCR in interval: 混淆矩阵与分类指标 / 混淆矩阵：预测结果×真实标签 / 精确率=TP /(TP+FP) / 实际正例 / 实际负例 / 召回率=TP / (TP +FN) / 预测正例 / TP真正例 / FP假正例 / F1 = 2PR / (P + R) / TN真负例 / 预测负例 / FN假负例 / F1：精确率与召回率的调和平均 / TP/FP/FN/TN依次为真正例、假正例、假负例、真负例 / 准确率在类别不平衡时会误导 / 总结：评估流程与易错点 / 流程：划分数据→训练→验证选择→测试一次 / 验证集只用于调参，…
- raw diagnostics: **keyword** top=725.2s score=0.200 hit1=Y hit3=Y err=0ms ; **asr** top=34.3s score=0.608 hit1=N hit3=Y err=662290ms ; **ocr** top=698.0s score=0.610 hit1=Y hit3=Y err=0ms ; **fusion** top=708.0s score=0.607 hit1=Y hit3=Y err=0ms
- rationale: 第 14 页口播原句片段（“记住，测试集只能用一次，验证集才是用来调参的”）。
- **FLAGS**: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.86），请核对 ASR 转写误差或改 query

## lm04 · lecture_main · dev · paraphrase

- **query**: 训练集上很准的模型，为什么换一批新数据就不行了？
- **intervals_ms**: [[96840, 144880]]  (target_slide: 3)
- ASR in interval: 接下来看两种常见的问题 切你和是指模型连训练级都学不好 训练误差和验证误差都很高 通常说明,模型太简单,或者特征不够 过你和恰好相反,模型在训练集上表现非常好 误差还在一直下降 可是换一批没见过的数据,误差却升高了 这说明,模型把训练样本里的噪声和偶然细节也背了下来 而没有抓住真正通用的规律 我们可以把数据里的规律分成信号和噪声 模型容量越大,训练数据越少,就越容易把噪声当成信号。 判断过你和的一个直观信号,就是训练误差持续下降,而验证误差先降后升。
- OCR in interval: 训练集、验证集与测试集 / ·训练集：学习参数，通过梯度更新权重 / 验证集：选模型、调超参数，不更新权重 / ）测试集：留到最后，只做一次独立检验 / 常见比例6：2：2；数据少时可用交叉验证 / ，划分先打乱，并保持各类别比例一致 / 欠拟合与过拟合 / ·欠拟合：训练集和验证集都差，模型太简单 / ·过拟合：训练集很好，验证集却变差 / ，过拟合的本质：记住了噪声，没有抓住规律 / 信号VS噪声：容量越大、数据越少，越易过拟合 / ·信号：训练误差继续降，验证误差先降后升
- raw diagnostics: **keyword** top=109.9s score=0.105 hit1=Y hit3=Y err=0ms ; **asr** top=699.5s score=0.730 hit1=N hit3=N err=554610ms ; **ocr** top=0.0s score=0.673 hit1=N hit3=Y err=96840ms ; **fusion** top=699.5s score=0.693 hit1=N hit3=N err=554610ms
- rationale: 改述第 3 页“模型在训练集上表现非常好……换一批没见过的数据，误差却升高了”，非口播原句。

## lm05 · lecture_main · dev · paraphrase

- **query**: 想让模型自动挑出真正有用的特征，可以加哪种惩罚项？
- **intervals_ms**: [[348800, 406480]]  (target_slide: 8)
- ASR in interval: 除了平方核, 还有另一种常见的政则化方式, 是在损失函数里, 加上权重绝对职之核作为惩罚项。 它和平方和最大的区别在于, 绝对职在零点附近, 不是光滑的。 优化过程中, 更容易把一部分, 本来就不重要的权重,直接压倒零。 结果就是,模型变得稀疏, 很多特征对应的权重是零, 相当于自动做了一次特征选择。 这样的好处有三个, 一是模型更简单, 可解释性更好, 我们能看出,哪些特征真正被用到了。 二是,在高为稀疏的场景里,更省内存。 三是,当特征很多, 样本很少时, 它能帮我们, 筛掉无关的输入。 当然, 当然,如果惩罚细数太大,也会把有用的权重一起压掉,导致欠你和。 所以,两种政策化各有测重,可以结合验证及表现来选择。
- OCR in interval: L2正则化：让权重更小 / L2正则化（权重衰减） / 损失=原损失+入·∑W²（参数平方和惩罚项） / 入= 0.01 (示例) / 入越大，惩罚越强；入太大会欠拟合 / ·权重被压小→模型输出更平滑 / L1正则化与稀疏性 / L1正则化：惩罚绝对值之和 / 损失=原损失+入·|wl / 部分权重被压到恰好为0→稀疏解 / 作用：特征选择、可解释、省内存 / ·入过大→把有用权重也压掉→欠拟合
- raw diagnostics: **keyword** top=189.0s score=0.091 hit1=N hit3=Y err=159760ms ; **asr** top=189.0s score=0.579 hit1=N hit3=N err=159760ms ; **ocr** top=0.0s score=0.576 hit1=N hit3=N err=348800ms ; **fusion** top=18.0s score=0.565 hit1=N hit3=N err=330800ms
- rationale: 改述第 8 页 L1 正则化的效果“很多特征对应的权重是零，相当于自动做了一次特征选择”，非口播原句。

## lm06 · lecture_main · dev · paraphrase

- **query**: 训练样本不够多时，怎样用已有的数据变出更多样本？
- **intervals_ms**: [[462800, 522600]]  (target_slide: 10)
- ASR in interval: 再来说,数据增强 当训练样本不够多的时候 我们可以对已有的样本 做一些不改变语音的变换 生成更多样的训练数据 对图像来说 常见的有水平翻转 小幅旋转 随机采减,调整亮度对比度 或者加一点噪声,对文本来说,可以用同一词替换,回忆,随机删除,或交换词语。 这些变换,让模型在每一轮看到的样本都不太一样,相当于扩充了有效的数据量,也能让它对位置,光照这类无关变化不那么敏感, 从而减少过你和。 不过有两点要注意,第一,增强不能改变真实的标签,比如,手写数字做了翻转之后,可能就不是原来的数字了。 第二,增强的强度要合适,太弱起不到作用,太强反而会引入噪声。 屏幕上也列了几种常见做法,大家在图像和文本任务里都可以灵活使用。
- OCR in interval: Dropout：随机失活 / Dropout丢弃率p=0.5 / ·训练时随机关闭一部分神经元 (常用：关闭一半) / ·每次更新都在训练不同的子网络→类似集成 / 推理时不再丢弃，权重按保留比例缩放 / ）常与全连接层配合，减轻过拟合 / 数据增强：让样本更多样 / 数据增强DataAugmentation / 图像：翻转、旋转、裁剪、色彩扰动、加噪 / ·文本：同义替换、回译、随机删除、词序交换 / ，扩充有效样本，降低对位置、光照等无关变化的敏感 / 原则：不能改变真实标签；增强强度要适中
- raw diagnostics: **keyword** top=465.4s score=0.231 hit1=Y hit3=Y err=0ms ; **asr** top=470.9s score=0.757 hit1=Y hit3=Y err=0ms ; **ocr** top=464.0s score=0.559 hit1=Y hit3=Y err=0ms ; **fusion** top=470.9s score=0.718 hit1=Y hit3=Y err=0ms
- rationale: 改述第 10 页数据增强的动机与做法“对已有的样本做一些不改变语义的变换，生成更多样的训练数据”。

## lm07 · lecture_main · dev · screen

- **query**: 课件里把 Early Stopping 的耐心值设成了几轮？
- screen_terms（应只出现在画面、不出现在 ASR）: ['Early Stopping', 'patience', '耐心值', '5']
- **intervals_ms**: [[247600, 290400]]  (target_slide: 6)
- ASR in interval: 接下来介绍一个非常实用的技巧 早停 他的想法很朴素 训练过程中一直盯着验证极上的损失 如果验证损失,连续若干轮都没有再下降 说明模型很可能已经开始过你和了 这时候就不要再等 直接把训练停下来 屏幕上给出了这种方法对应的英文名 还有容忍轮数的设置 也就是连续多少轮没有进步 才允许停止 这个数值大家一定要记下来 停下之后 我们取验证表现最好的那一版权重作为最终模型,而不是最后一轮的结果。 这样既省了训练时间,也避免了模型在训练极上越悲越熟。
- OCR in interval: 学习曲线与训练曲线诊断 / ，每轮记录训练损失与验证损失，画在同一张图上 / 两条曲线都高、彼此接近→欠拟合 / ·训练损失低、验证损失高且差距拉大→过拟合 / 验证损失回升的位置→保存最优模型或早停 / 曲线还能提示：学习率是否合适、轮数够不够 / 早停法：什么时候停下来 / 早停EarlyStopping / 监控验证集损失：连续多轮不改善就提前停止 / patience = 5 / 耐心值5：容忍5轮没有进步 / 保存验证表现最好的那一版权重，而不是最后一轮
- raw diagnostics: **keyword** top=248.0s score=0.140 hit1=Y hit3=Y err=0ms ; **asr** top=597.4s score=0.545 hit1=N hit3=Y err=307020ms ; **ocr** top=248.0s score=0.604 hit1=Y hit3=Y err=0ms ; **fusion** top=258.0s score=0.585 hit1=Y hit3=Y err=0ms
- rationale: 仅画面题：Early Stopping、耐心值与数字 5 只写在第 6 页幻灯片；口播只说“早停/容忍轮数/连续多少轮”，未念出这些词或数字。

## lm08 · lecture_main · dev · screen

- **query**: Dropout 的丢弃率 p 取了多少？
- screen_terms（应只出现在画面、不出现在 ASR）: ['Dropout', '丢弃率', 'p', '0.5']
- **intervals_ms**: [[406480, 462800]]  (target_slide: 9)
- ASR in interval: 第三个常用的手段,叫随机失活。 它的做法是,在训练的时候,每一次前向传播,都按一定代率随机关闭一部分神经员, 让他们的输出暂时变成零,这一轮里被关掉的神经员,下一轮又会重新参与。 这样一来,每次参数更新其实是在一个不同的字网络上进行的,模型就不能过度依赖某几个特定的神经员相当于一种廉价的集成 学习。 到了推理阶段,我们就不再随机关闭了。 而是让所有神经员都参与,并且把全重案保留的比例缩放,保持输出的期望大致不变。 屏幕上给出了一个常用的关闭比例,大家做实验时可以对照着设置。 这种方法通常用在参数量比较大的全连阶层上 可以明显减轻过你和 但和规矣化层一起使用时 要注意两者的配合
- OCR in interval: L1正则化与稀疏性 / L1正则化：惩罚绝对值之和 / 损失=原损失+入·|wl / 部分权重被压到恰好为0→稀疏解 / 作用：特征选择、可解释、省内存 / ·入过大→把有用权重也压掉→欠拟合 / Dropout：随机失活 / Dropout丢弃率p=0.5 / ·训练时随机关闭一部分神经元 (常用：关闭一半) / ·每次更新都在训练不同的子网络→类似集成 / 推理时不再丢弃，权重按保留比例缩放 / ）常与全连接层配合，减轻过拟合
- raw diagnostics: **keyword** top=408.0s score=0.093 hit1=Y hit3=Y err=0ms ; **asr** top=232.3s score=0.423 hit1=N hit3=N err=174180ms ; **ocr** top=408.0s score=0.614 hit1=Y hit3=Y err=0ms ; **fusion** top=408.0s score=0.564 hit1=Y hit3=Y err=0ms
- rationale: 仅画面题：Dropout、丢弃率 p 与 0.5 只写在第 9 页幻灯片；口播只说“随机失活/关闭一半”，未念 Dropout、丢弃率或 p。

## lm09 · lecture_main · dev · screen

- **query**: Batch Normalization 一般放在网络的什么位置？
- screen_terms（应只出现在画面、不出现在 ASR）: ['Batch Normalization', '批归一化']
- **intervals_ms**: [[522600, 577040]]  (target_slide: 11)
- ASR in interval: 下面介绍一种在深层网络里非常常用的技巧。 训练深层网络时,前面层的参数一更新,后面层收到的输入分布就会跟着变化。 层数越多,这种飘移越难控制。 一种办法是在每个小批次上,先算出这一层输出的均值和方差,把数据拉回到均值为0,方差接近1的范围,再 交给下一层。 这样每一层看到的输入分布更稳定,训练就可以用更大的学习率,收敛也更快。 为了让网络保留表达能力,我们还会给每个通道配上可学习的缩放和偏移,让模型自己决定要不要把分布调整回去。 推理的时候没有批刺可统计,一般使用训练过程中累积的滑动平均,屏幕上还写了这种层通常放在什么位置, 大家对照着记一下。
- OCR in interval: 数据增强：让样本更多样 / 数据增强DataAugmentation / 图像：翻转、旋转、裁剪、色彩扰动、加噪 / ·文本：同义替换、回译、随机删除、词序交换 / ，扩充有效样本，降低对位置、光照等无关变化的敏感 / 原则：不能改变真实标签；增强强度要适中 / 批归一化：让每层输入更稳定 / 批归一化BatchNormalization / ·按小批次统计均值与方差，做标准化 / 让每层输入分布更稳定，可用更大学习率 / 可学习的缩放与偏移，保留表达能力 / 常放在卷积层／全连接层之后、激活函数之前
- raw diagnostics: **keyword** top=524.0s score=0.162 hit1=Y hit3=Y err=0ms ; **asr** top=523.0s score=0.515 hit1=Y hit3=Y err=0ms ; **ocr** top=408.0s score=0.447 hit1=N hit3=Y err=114600ms ; **fusion** top=523.0s score=0.493 hit1=Y hit3=Y err=0ms
- rationale: 仅画面题：英文名 Batch Normalization 只在第 11 页幻灯片；口播用“这种归一化层”指代。答案（卷积层/全连接层之后、激活函数之前）也只写在幻灯片。

## lm10 · lecture_main · dev · mixed

- **query**: 老师说的在损失里加参数平方和的那个惩罚项，屏幕上给的 λ 是多少？
- **intervals_ms**: [[290400, 348800]]  (target_slide: 7)
- ASR in interval: 说完了早停,我们再看正则话。 过你和的一个典型表现,是模型把某些权重调得特别大,对输入里的细微波动过度敏感。 一个直接的办法,是在原来的损失函数里加一项参数平方和的惩罚项, 让权重在你和数据的同时景量小。 这样模型输出,会变得更平滑。 不至于因为某个特征的少量变化,就大幅摆动。 前面那个系数,Lambda控制惩罚的强弱, 它也是一个需要调的超参数。 屏幕上给了一个势力取值,Lambda越大, 对权重的压制就越强。 如果Lambda太大,模型会被压得过于简单, 反而出现欠你和。 所以要在验证级上选择合适的Lambda。 在加入平方核惩罚之后, T度下降每一步, 除了你和数据, 还会让权重稍微往零的方向缩一点。 这就是政则化在优化过程里的直观效果。
- OCR in interval: 早停法：什么时候停下来 / 早停EarlyStopping / 监控验证集损失：连续多轮不改善就提前停止 / patience = 5 / 耐心值5：容忍5轮没有进步 / 保存验证表现最好的那一版权重，而不是最后一轮 / L2正则化：让权重更小 / L2正则化（权重衰减） / 损失=原损失+入·∑W²（参数平方和惩罚项） / 入= 0.01 (示例) / 入越大，惩罚越强；入太大会欠拟合 / ·权重被压小→模型输出更平滑
- raw diagnostics: **keyword** top=301.1s score=0.200 hit1=Y hit3=Y err=0ms ; **asr** top=301.1s score=0.690 hit1=Y hit3=Y err=0ms ; **ocr** top=292.0s score=0.533 hit1=Y hit3=Y err=0ms ; **fusion** top=301.1s score=0.658 hit1=Y hit3=Y err=0ms
- rationale: 口播说明“在损失函数里加参数平方和的惩罚项”并提到 λ，但取值 0.01 只写在幻灯片；需口播定位 + 画面读数。

## lm11 · lecture_main · dev · mixed

- **query**: 老师提到先预热再按余弦下降，屏幕上给的这个调度方法英文名是什么？
- **intervals_ms**: [[577040, 636600]]  (target_slide: 12)
- ASR in interval: 最后,我们来聊一聊学习率怎么随训练过程变化。 固定一个学习率往往很难两全。 前期太小学的慢,后期太大,又会在最优点附近来回震荡。 常见的做法是做学习率调度。 训练刚开始时,参数还是随机的,梯度方向不太可靠。 所以,先用一个很小的学习率,在若干轮里,逐渐把它升到峰值,这一步叫预热。 达到峰值以后,在按照鱼咸曲线的形状,平滑地把学习率降到接近0,前期下降慢,步子大,能快速接近好的区域, 后期下降快,步子小,方便精细收敛。 屏幕上也给出了这种调度方法的英文名称 以及两个需要重点调整的量 峰值学习率和预热轮数 实际使用时还可以结合验证级曲线 判断峰值是否合适 如果损失震荡的厉害 通常要适当调低
- OCR in interval: 批归一化：让每层输入更稳定 / 批归一化BatchNormalization / ·按小批次统计均值与方差，做标准化 / 让每层输入分布更稳定，可用更大学习率 / 可学习的缩放与偏移，保留表达能力 / 常放在卷积层／全连接层之后、激活函数之前 / 学习率调度：预热与余弦退火 / 余弦退火CosineAnnealing / 预热：学习率从小逐渐升到峰值 / 再按余弦曲线逐步下降，接近0 / 前期步子大，后期步子小，便于精细收敛 / 需调：峰值学习率、预热轮数
- raw diagnostics: **keyword** top=617.4s score=0.171 hit1=Y hit3=Y err=0ms ; **asr** top=617.4s score=0.688 hit1=Y hit3=Y err=0ms ; **ocr** top=578.0s score=0.655 hit1=Y hit3=Y err=0ms ; **fusion** top=617.4s score=0.681 hit1=Y hit3=Y err=0ms
- rationale: 口播描述“先预热再按余弦曲线下降”，英文名 Cosine Annealing 只写在幻灯片。

## lm12 · lecture_main · dev · mixed

- **query**: 老师说的那个把精确率和召回率合起来的指标，屏幕上的公式怎么写？
- **intervals_ms**: [[636600, 696600]]  (target_slide: 13)
- ASR in interval: 讲完模型和训练技巧 我们再回到评估本身 对分类问题只看准确率往往不够 尤其是当政府样本很不平衡的时候 这时候,可以用混淆矩阵,把预测结果和真实标签交叉列成一张表。 真正力是实际为正,预测也为正,假正力是实际为负,却被预测为正。 假负力是实际为正,却被预测为负,真负力则是两边多为负。 在这四个数的基础上,精确率回答的是,在所有被预测为正的样本里,真正为正的占多少。 照回律回答的是,在所有实际为正的样本里被我们找出来的战多少,两者常常此消彼长,为了综合衡量, 通常会用一个指标把精确率和照回律合起来,具体公式就写在屏幕上,大家对照着记一下。 另外,准确率在多数类战绝对优势时会给出误导性的高分。
- OCR in interval: 学习率调度：预热与余弦退火 / 余弦退火CosineAnnealing / 预热：学习率从小逐渐升到峰值 / 再按余弦曲线逐步下降，接近0 / 前期步子大，后期步子小，便于精细收敛 / 需调：峰值学习率、预热轮数 / 混淆矩阵与分类指标 / 混淆矩阵：预测结果×真实标签 / 精确率=TP /(TP+FP) / 实际正例 / 实际负例 / 召回率=TP / (TP +FN) / 预测正例 / TP真正例 / FP假正例 / F1 = 2PR / (P + R) / TN真负例 / 预测负例 / FN假负例 / F1：…
- raw diagnostics: **keyword** top=682.1s score=0.169 hit1=Y hit3=Y err=0ms ; **asr** top=682.1s score=0.753 hit1=Y hit3=Y err=0ms ; **ocr** top=524.0s score=0.523 hit1=N hit3=Y err=112600ms ; **fusion** top=682.1s score=0.704 hit1=Y hit3=Y err=0ms
- rationale: 口播提到“用一个指标把精确率和召回率合起来，具体公式写在屏幕上”；F1 公式只在幻灯片。

## lm13 · lecture_main · dev · absent

- **query**: 食堂中午几点开始供应午饭？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** top=226.7s score=0.071 (no-answer) | top3 scores 0.071,0.040,0.029 ; **asr** top=725.2s score=0.383 (no-answer) | top3 scores 0.383,0.361,0.361 ; **ocr** top=248.0s score=0.294 (no-answer) | top3 scores 0.294,0.274,0.242 ; **fusion** top=725.2s score=0.354 (no-answer) | top3 scores 0.354,0.348,0.334
- rationale: 片中只讲模型评估与正则化，没有任何食堂供餐信息，且不使用片中术语。

## lm14 · lecture_main · dev · absent

- **query**: 学校图书馆周末几点闭馆？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** empty ; **asr** top=360.6s score=0.449 (no-answer) | top3 scores 0.449,0.434,0.408 ; **ocr** top=248.0s score=0.351 (no-answer) | top3 scores 0.351,0.329,0.317 ; **fusion** top=584.6s score=0.413 (no-answer) | top3 scores 0.413,0.397,0.394
- rationale: 片中没有图书馆开放时间信息，且不使用片中术语。

## lm15 · lecture_main · dev · absent

- **query**: 校园网密码忘了应该去哪里重置？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** top=735.6s score=0.021 (no-answer) | top3 scores 0.021,0.016 ; **asr** top=554.6s score=0.507 (no-answer) | top3 scores 0.507,0.476,0.465 ; **ocr** top=408.0s score=0.460 (no-answer) | top3 scores 0.460,0.421,0.408 ; **fusion** top=554.6s score=0.483 (no-answer) | top3 scores 0.483,0.461,0.452
- rationale: 片中没有校园网或密码重置信息，且不使用片中术语。

## lm16 · lecture_main · dev · absent

- **query**: 这学期期中考试的考场安排在哪栋教学楼？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** top=71.4s score=0.083 (no-answer) | top3 scores 0.083,0.025 ; **asr** top=584.6s score=0.415 (no-answer) | top3 scores 0.415,0.408,0.404 ; **ocr** top=198.0s score=0.345 (no-answer) | top3 scores 0.345,0.327,0.323 ; **fusion** top=584.6s score=0.397 (no-answer) | top3 scores 0.397,0.391,0.387
- rationale: 片中没有考试安排信息，且不使用片中术语。

## bt01 · blind_test · test · exact

- **query**: 意思相近的词，向量也应该相近
- **intervals_ms**: [[0, 31600]]  (target_slide: 1)
- ASR in interval: 大家好,这一节我们聊自然语言处理里的文本表示, 以及注意力机制是怎么走到今天的。 计算机只认识数字,第一步是把文本变成数值向量。 好的表示要保留语意,意思相近的词,向量也应该相近, 还要处理变成句子,保留持续信息。 早期靠统计,比如磁带和磁瓶, 后来有了仇密词向量,再往后使循环网络和注意力。 我们沿着这条线索往下看
- OCR in interval: 从符号到向量：文本表示 / ·计算机只认识数字，文本必须先变成向量 / 好表示：语义相近、能处理变长与词序 / 早期：词袋、词频等统计表示 / 后来：稠密词向量→循环网络→注意力 / 自制课件·合成语音·非真实课堂
- raw diagnostics: **keyword** top=12.3s score=0.522 hit1=Y hit3=Y err=0ms ; **asr** top=12.3s score=0.823 hit1=Y hit3=Y err=0ms ; **ocr** top=140.0s score=0.663 hit1=N hit3=Y err=108400ms ; **fusion** top=12.3s score=0.776 hit1=Y hit3=Y err=0ms
- rationale: 第 1 页口播原句片段，说明好的文本表示应保留语义相似性。

## bt02 · blind_test · test · exact

- **query**: 只统计每个词出现了多少次
- **intervals_ms**: [[67400, 98640]]  (target_slide: 3)
- ASR in interval: 有了磁表,最直接的表示就是磁带。 它不管磁的先后顺序,只统计每个磁出现了多少次, 整个句子就变成和磁表一样长的像量, 每一围记录对硬磁的评词。 比如,猫追狗和狗追猫,用磁带表示出来完全一样。 优点是简单、可解释、计算快、缺点是丢失 词续和上下文,而且项量非常稀疏, 词表有几万维,大部分位置都是零。
- OCR in interval: 分词与词表 / ·分词Tokenization：把句子切成词或子词 / 词表Vocabulary：每个单位对应一个整数ID / 子词切分BPE（字节对编码） / 生词拆成更小片段，缓解未登录词OOV；未知词记作UNK / 词表过大→参数多；过小→信息丢失 / 词袋模型：只数词，不看顺序 / ）句子→词频向量：维度=词表大小 / ）每一维=该词在句中出现的次数 / ）优点：简单、可解释、训练快 / 缺点：忽略词序与上下文；向量很稀疏 / ）例：猫追狗与狗追猫的词袋向量相同
- raw diagnostics: **keyword** top=71.2s score=0.375 hit1=Y hit3=Y err=0ms ; **asr** top=71.2s score=0.637 hit1=Y hit3=Y err=0ms ; **ocr** top=68.0s score=0.509 hit1=Y hit3=Y err=0ms ; **fusion** top=71.2s score=0.611 hit1=Y hit3=Y err=0ms
- rationale: 第 3 页口播原句片段，描述词袋模型的核心做法。
- **FLAGS**: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.82），请核对 ASR 转写误差或改 query

## bt03 · blind_test · test · exact

- **query**: 编码器先把输入的整句话读进去
- **intervals_ms**: [[224320, 264320]]  (target_slide: 7)
- ASR in interval: 把循环网络串起来,就能做序列到序列的任务, 比如机器翻译、文本摘要和对话。 模型有一个编码器和一个解码器编码器先把输入的整句话读进去, 压缩成一个固定长度的上下文项量。 解码器再从这个项量出发,一个词一个词的生成输出。 这里有一个明显的瓶颈,不管输入五个词还是五十个词, 都要挤进同一个项量。 长句子的信息难免丢失。 而且,解码器每一步都依赖上一步的输出。 为了在解码时能回看输入的各个位置,研究者加入了注意力机制。
- OCR in interval: 循环神经网络RNN与LSTM / ·RNN：按顺序读入，隐藏状态传递上文 / 长序列→梯度消失／梯度爆炸 / LSTM长短期记忆网络 / ，遗忘门、输入门、输出门，控制信息流 / ·缓解长距离依赖，但仍需逐步计算、训练较慢 / Seq2Seq：编码器与解码器 / ·输入序列→编码器→上下文向量→解码器→输出序列 / 应用：机器翻译、文本摘要、对话 / 固定长度上下文向量=信息瓶颈 / 解码器自回归：每一步依赖上一步的输出 / ·注意力机制由此诞生：解码时回看输入
- raw diagnostics: **keyword** top=231.7s score=0.542 hit1=Y hit3=Y err=0ms ; **asr** top=231.7s score=0.711 hit1=Y hit3=Y err=0ms ; **ocr** top=226.0s score=0.606 hit1=Y hit3=Y err=0ms ; **fusion** top=231.7s score=0.690 hit1=Y hit3=Y err=0ms
- rationale: 第 7 页口播原句片段，描述 Seq2Seq 编码器的动作。

## bt04 · blind_test · test · exact

- **query**: 查询和每个键算相似度
- **intervals_ms**: [[264320, 303960]]  (target_slide: 8)
- ASR in interval: 注意力机制的直觉很自然,解码器生成每一个词时,不应该只看一个固定的项量,而是应该回看输入序列,把注意力放在当前最 相关的位置。 具体做的时候,当前状态会生成一个查询,输入里的每个位置都提供建核质。 查詢和每個見算相似度 經過規矣化得到一組權重 再用這些權重對職做加權求和 就得到這一步的上下文象量 比如翻譯時 生成蘋果的英文 權重會集中在對應的那個詞上 信息瓶頸就這樣被打破了 模型可以動態的聚焦輸入的不同部分
- OCR in interval: Seq2Seq：编码器与解码器 / ·输入序列→编码器→上下文向量→解码器→输出序列 / 应用：机器翻译、文本摘要、对话 / 固定长度上下文向量=信息瓶颈 / 解码器自回归：每一步依赖上一步的输出 / ·注意力机制由此诞生：解码时回看输入 / 注意力机制：按需回看输入 / Query、Key、Value / ）Query与每个Key算相似度→归一化权重 / 用权重对Value加权求和，得到上下文向量 / 翻译时自动对齐：苹果→apple / ·打破固定瓶颈，动态聚焦相关信息
- raw diagnostics: **keyword** top=281.8s score=0.286 hit1=Y hit3=Y err=0ms ; **asr** top=281.8s score=0.727 hit1=Y hit3=Y err=0ms ; **ocr** top=266.0s score=0.526 hit1=Y hit3=Y err=0ms ; **fusion** top=281.8s score=0.687 hit1=Y hit3=Y err=0ms
- rationale: 第 8 页口播原句片段，描述注意力权重的计算。
- **FLAGS**: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.67），请核对 ASR 转写误差或改 query

## bt05 · blind_test · test · exact

- **query**: 把句子的词打乱，只要每个词还在，结果几乎一样
- **intervals_ms**: [[376200, 410800]]  (target_slide: 11)
- ASR in interval: 自注意力有一个天生的缺陷,它只看内容,不管顺序。 把句子的词打乱,只要每个词还在,结果几乎一样。 所以,需要额外把位置信息注入进去。 常见做法是,为每个位置准备一个固定长度的项量, 用不同频率的周期函数生成,再把它和对应位置的词、项量相加。 这样即使两个词的内容相同出现在不同位置时,表示也会不一样。 屏幕上的名称和用到的两类函数,请大家重点记一下。
- OCR in interval: 多头注意力 / 多头注意力Multi-HeadAttention / ·把Q、K、V投影到h组子空间，各自计算注意力 / 8个头，每个头64维（dmodel=512） / 不同头关注不同关系：语法、指代、位置.... / ·拼接各头输出，再做一次线性变换 / 位置编码PositionalEncoding / 位置编码PositionalEncoding / 自注意力不感知顺序：打乱词序，结果几乎不变 / 用正弦与余弦两个三角函数生成固定位置向量 / 偶数维sin，奇数维cos；不同维度不同频率 / 与词向量相加后送…
- raw diagnostics: **keyword** top=381.3s score=0.955 hit1=Y hit3=Y err=0ms ; **asr** top=381.3s score=0.906 hit1=Y hit3=Y err=0ms ; **ocr** top=68.0s score=0.531 hit1=N hit3=N err=308200ms ; **fusion** top=381.3s score=0.807 hit1=Y hit3=Y err=0ms
- rationale: 第 11 页口播原句片段，说明自注意力不感知顺序、需要位置信息。

## bt06 · blind_test · test · exact

- **query**: 预训练加微调的范式，把大规模语料上学到的语言知识迁移到下游任务
- **intervals_ms**: [[489720, 536320]]  (target_slide: 14)
- ASR in interval: 简单回顾一下 文本表示经历了三个阶段 最早是磁带和磁瓶统计 靠技术简单但丢掉了顺序 然后是把磁印设成 绸密向量的静态表示 与亦相近的磁向量也相近 再后来是循环网络 序列到序列模型直到注意力机制 表示开始随上下文动态变化 注意力让每个位置 都能直接看到其他位置 多种病情的投影从不同子空间捕捉关系 固定的位置向量补上顺序 再加上让深层网络稳定训练的结构 最终形成了完全病情的Transformer 最后预训练家微调的范世 把大规模预料上学到的语言知识 迁移到下游任务
- OCR in interval: 预训练与微调：BERT / BERT：双向Transformer编码器 / 预训练+微调：通用表示→下游任务 / 掩码语言模型MaskedLM：遮住部分词，根据上下文还 / 原 / ：下一句预测NSP：判断两句话是否前后相连 / 分类、问答、序列标注：加输出层，用少量标注微调 / 总结：从词袋到注意力 / ·文本表示：离散统计→稠密向量→上下文相关 / 词袋与TF-IDF：靠计数，简单但忽略词序 / ）词向量：语义相近的词，向量也相近 / RNN / LSTM →Seq2Seg →注意力→Transformer /…
- raw diagnostics: **keyword** top=530.3s score=0.344 hit1=Y hit3=Y err=0ms ; **asr** top=530.3s score=0.715 hit1=Y hit3=Y err=0ms ; **ocr** top=448.0s score=0.609 hit1=N hit3=Y err=41720ms ; **fusion** top=447.8s score=0.673 hit1=N hit3=Y err=41940ms
- rationale: 第 14 页口播原句片段（总结页；第 13 页只说“预训练加微调的范式”，不含后半句，可唯一指向第 14 页）。
- **FLAGS**: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.77），请核对 ASR 转写误差或改 query

## bt07 · blind_test · test · paraphrase

- **query**: 分词切得太粗或者太细，各会带来什么问题？
- **intervals_ms**: [[31600, 67400]]  (target_slide: 2)
- ASR in interval: 先看分词 中文没有天然的空格 需要决定把句子切成哪些单位 切得太粗 词表大 还会遇到没见过的词 切得太细 序列变长 语异变弱 常见的折中 是把不常见的词 拆成更小的片段 既能控制词表大小 又能在遇到生词时 用熟悉的片段拼出来 之后把所有出现过的单位 收集起来 建成磁表,每个单位分配一个整数编号。 磁表太大,陷入矩阵参数多,太小,信息又会丢失。
- OCR in interval: 从符号到向量：文本表示 / ·计算机只认识数字，文本必须先变成向量 / 好表示：语义相近、能处理变长与词序 / 早期：词袋、词频等统计表示 / 后来：稠密词向量→循环网络→注意力 / 自制课件·合成语音·非真实课堂 / 分词与词表 / ·分词Tokenization：把句子切成词或子词 / 词表Vocabulary：每个单位对应一个整数ID / 子词切分BPE（字节对编码） / 生词拆成更小片段，缓解未登录词OOV；未知词记作UNK / 词表过大→参数多；过小→信息丢失
- raw diagnostics: **keyword** top=38.2s score=0.158 hit1=Y hit3=Y err=0ms ; **asr** top=38.2s score=0.720 hit1=Y hit3=Y err=0ms ; **ocr** top=32.0s score=0.564 hit1=Y hit3=Y err=0ms ; **fusion** top=38.2s score=0.689 hit1=Y hit3=Y err=0ms
- rationale: 改述第 2 页“切得太粗，词表会很大……切得太细，序列变长，语义也会变弱”，非口播原句。

## bt08 · blind_test · test · paraphrase

- **query**: 一个词在很多篇文档里都出现，为什么它的权重反而要降低？
- **intervals_ms**: [[98640, 139120]]  (target_slide: 4)
- ASR in interval: 词带的问题是,所有词一是同人, 项的、是、了这种常见的词, 反而可能占很高的评词。 一个经典改进,是词评与逆文档频率的结合, 一个词在当前文档里出现的越多,它越重要。 但如果它在很多文档里都出现,说明太普通, 权重就该降下来。 把两部分相乘,就得到每个词的权重在拼成相量。 计算时,逆文档频率,用总文档数, 除以包含该词的文档数,再取对数, 屏幕上给出了公式和算力。 这样处理后,常见虚词被压低,有代表性的词被凸显出来。
- OCR in interval: 词袋模型：只数词，不看顺序 / ）句子→词频向量：维度=词表大小 / ）每一维=该词在句中出现的次数 / ）优点：简单、可解释、训练快 / 缺点：忽略词序与上下文；向量很稀疏 / ）例：猫追狗与狗追猫的词袋向量相同 / TF-IDF：给重要的词加权 / ·TF：词在当前文档中出现的频率 / TF-IDF = TF x IDF / IDF=log(N /df)：越少见的词越有区分度 / 例：log(1000 / 10) = log 100 / ）常见虚词（的、是、了）权重被压低
- raw diagnostics: **keyword** top=113.7s score=0.216 hit1=Y hit3=Y err=0ms ; **asr** top=110.4s score=0.676 hit1=Y hit3=Y err=0ms ; **ocr** top=100.0s score=0.591 hit1=Y hit3=Y err=0ms ; **fusion** top=110.4s score=0.659 hit1=Y hit3=Y err=0ms
- rationale: 改述第 4 页“如果它在很多文档里都出现，说明太普通，权重就该降下来”，非口播原句。

## bt09 · blind_test · test · paraphrase

- **query**: 循环网络为什么记不住很早之前出现的信息？
- **intervals_ms**: [[181200, 224320]]  (target_slide: 6)
- ASR in interval: 此代和此象量都没有真正处理顺序。 徐环神经网络按顺序一个词一个词的读, 每一步把当前输入和上一步的隐藏状态结合, 得到新的状态再传给下一步。 这个隐藏状态就像不断更新的记忆可以携带上文。 可是序列異常,誤差反向傳播要經過很多步,容易出現T度消失或者爆炸,模型就很難記住很早之前的內容。 長短期記憶網絡對此做了改進,它已入幾個門控單元,分別決定,忘掉多少就信息,寫入多少新信息,輸出多少當前狀 態。 但它仍然要逐步計算,序列比較慢。
- OCR in interval: 词向量与Word2Vec / Word2Vec：把词映射为稠密向量 / 分布式假设：上下文相似的词，语义相近 / CBOW：用上下文预测中心词 / Skip-gram：用中心词预测上下文 / 可做类比：king － man + woman  queen / 循环神经网络RNN与LSTM / ·RNN：按顺序读入，隐藏状态传递上文 / 长序列→梯度消失／梯度爆炸 / LSTM长短期记忆网络 / ，遗忘门、输入门、输出门，控制信息流 / ·缓解长距离依赖，但仍需逐步计算、训练较慢
- raw diagnostics: **keyword** top=504.8s score=0.130 hit1=N hit3=N err=280510ms ; **asr** top=504.8s score=0.691 hit1=N hit3=N err=280510ms ; **ocr** top=182.0s score=0.589 hit1=Y hit3=Y err=0ms ; **fusion** top=504.8s score=0.628 hit1=N hit3=Y err=280510ms
- rationale: 改述第 6 页“序列一长，误差反向传播要经过很多步……模型就很难记住很早之前的内容”，非口播原句。

## bt10 · blind_test · test · paraphrase

- **query**: Transformer 为什么能一次并行处理整个序列？
- **intervals_ms**: [[303960, 343480]]  (target_slide: 9)
- ASR in interval: Transformer乾脆把循環結構去掉 完全依賴注意力 它有一種特殊的注意力 教字注意力 查询、戒合值都来自同一个输入序列 每个位置都能和序列里所有位置直接交互 计算时,把查询和每个建作内机 除以一个和像量维度有关的缩放因子 再经过归移化,最后对职加权求和 这个缩放很重要 维度高时内机会变得很大 归移化后,几乎只有一个位置有响应 梯度会变得很小 由于所有位置可以并行计算 它比循环网络更容易在大规模数据上训练。
- OCR in interval: 注意力机制：按需回看输入 / Query、Key、Value / ）Query与每个Key算相似度→归一化权重 / 用权重对Value加权求和，得到上下文向量 / 翻译时自动对齐：苹果→apple / ·打破固定瓶颈，动态聚焦相关信息 / Transformer与自注意力 / ）Transformer：抛弃循环，所有位置并行计算 / 缩放点积注意力ScaledDot-ProductAttention / 公式：softmax(QK^T / √d k) V / 缩放因子√d k：防止点积过大、softmax 饱和 /…
- raw diagnostics: **keyword** top=463.1s score=0.323 hit1=N hit3=Y err=119620ms ; **asr** top=414.6s score=0.609 hit1=N hit3=Y err=71110ms ; **ocr** top=304.0s score=0.500 hit1=Y hit3=Y err=0ms ; **fusion** top=414.6s score=0.579 hit1=N hit3=Y err=71110ms
- rationale: 改述第 9 页“完全依赖注意力”“所有位置可以并行计算”，非口播原句。

## bt11 · blind_test · test · paraphrase

- **query**: 同时做多组注意力，比只做一组好在哪里？
- **intervals_ms**: [[343480, 376200]]  (target_slide: 10)
- ASR in interval: 但依一种注意力只能关注一种关系, 一个改进是并行的做多组注意力, 把查询、件、值、分别投影到不同的子空间, 每一组独立计算注意力, 最后拼接起来,再过一层线性变换。 不同的组可以关注不同的关系, 有的偏重语法,有的偏重指代。 屏幕上给出了组数和每一组的维度,大家记一下。 这种设计增加了模型容量、计算量和原来差不多, 因为每一组的维度相应变小了。
- OCR in interval: Transformer与自注意力 / ）Transformer：抛弃循环，所有位置并行计算 / 缩放点积注意力ScaledDot-ProductAttention / 公式：softmax(QK^T / √d k) V / 缩放因子√d k：防止点积过大、softmax 饱和 / 自注意力：Q、K、√都来自同一序列 / 多头注意力 / 多头注意力Multi-HeadAttention / ·把Q、K、V投影到h组子空间，各自计算注意力 / 8个头，每个头64维（dmodel=512） / 不同头关注不同关系：语法、…
- raw diagnostics: **keyword** top=346.8s score=0.231 hit1=Y hit3=Y err=0ms ; **asr** top=346.8s score=0.717 hit1=Y hit3=Y err=0ms ; **ocr** top=344.0s score=0.550 hit1=Y hit3=Y err=0ms ; **fusion** top=346.8s score=0.684 hit1=Y hit3=Y err=0ms
- rationale: 改述第 10 页“单一一种注意力只能关注一种关系……增加了模型容量”，非口播原句。

## bt12 · blind_test · test · paraphrase

- **query**: 为什么现在通常先在海量文本上训练，再针对具体任务调整？
- **intervals_ms**: [[447320, 489720]]  (target_slide: 13)
- ASR in interval: 最后来看预训练加微调的范式。 每个任务都从零训练,数据少时很难学好。 现在可以先在海量文本上预训链 让模型学会通用的语言表示 在针对具体任务微调 有一类很有代表性的模型 只用Transformer的编码器 并且同时看左右两边的上下文 预训链时有两个任务 一个是把句子里的一些词遮住 让模型根据剩下的上下文猜回来 另一个是判断两句话 是不是原本前后相连 预训训好以后 分类、问答、序列标注这些下游任务 只要在顶部加一个输出层 用少量标注数据微调就行
- OCR in interval: 残差连接与层归一化 / 残差连接ResidualConnection：输出=子层(x) / +X / 缓解梯度消失，保留原始输入信息 / 层归一化LayerNorm：对每个样本的特征维度归一化 / 稳定训练、加速收敛，不依赖批大小 / ·每个子层：LayerNorm(x +Sublayer(x) / 预训练与微调：BERT / BERT：双向Transformer编码器 / 预训练+微调：通用表示→下游任务 / 掩码语言模型MaskedLM：遮住部分词，根据上下文还 / 原 / ：下一句预测NSP：判断两句话是否前…
- raw diagnostics: **keyword** top=453.8s score=0.219 hit1=Y hit3=Y err=0ms ; **asr** top=453.8s score=0.641 hit1=Y hit3=Y err=0ms ; **ocr** top=0.0s score=0.436 hit1=N hit3=Y err=447320ms ; **fusion** top=453.8s score=0.596 hit1=Y hit3=Y err=0ms
- rationale: 改述第 13 页“现在可以先在海量文本上做预训练……再针对具体任务做微调”，非口播原句。

## bt13 · blind_test · test · screen

- **query**: BPE 是为了解决什么问题？
- screen_terms（应只出现在画面、不出现在 ASR）: ['BPE', '字节对编码', '未登录词', 'OOV']
- **intervals_ms**: [[31600, 67400]]  (target_slide: 2)
- ASR in interval: 先看分词 中文没有天然的空格 需要决定把句子切成哪些单位 切得太粗 词表大 还会遇到没见过的词 切得太细 序列变长 语异变弱 常见的折中 是把不常见的词 拆成更小的片段 既能控制词表大小 又能在遇到生词时 用熟悉的片段拼出来 之后把所有出现过的单位 收集起来 建成磁表,每个单位分配一个整数编号。 磁表太大,陷入矩阵参数多,太小,信息又会丢失。
- OCR in interval: 从符号到向量：文本表示 / ·计算机只认识数字，文本必须先变成向量 / 好表示：语义相近、能处理变长与词序 / 早期：词袋、词频等统计表示 / 后来：稠密词向量→循环网络→注意力 / 自制课件·合成语音·非真实课堂 / 分词与词表 / ·分词Tokenization：把句子切成词或子词 / 词表Vocabulary：每个单位对应一个整数ID / 子词切分BPE（字节对编码） / 生词拆成更小片段，缓解未登录词OOV；未知词记作UNK / 词表过大→参数多；过小→信息丢失
- raw diagnostics: **keyword** top=99.1s score=0.040 hit1=N hit3=Y err=31710ms ; **asr** top=524.8s score=0.454 hit1=N hit3=N err=457370ms ; **ocr** top=32.0s score=0.405 hit1=Y hit3=Y err=0ms ; **fusion** top=257.7s score=0.426 hit1=N hit3=Y err=190320ms
- rationale: 仅画面题：BPE、字节对编码、未登录词 OOV 只写在第 2 页幻灯片；口播只说“把不常见的词拆成更小的片段”“没见过的词”，未念 BPE/子词/未登录词。

## bt14 · blind_test · test · screen

- **query**: 缩放点积注意力里，softmax 之前要先除以什么？
- screen_terms（应只出现在画面、不出现在 ASR）: ['缩放点积注意力', 'softmax', '√d_k']
- **intervals_ms**: [[303960, 343480]]  (target_slide: 9)
- ASR in interval: Transformer乾脆把循環結構去掉 完全依賴注意力 它有一種特殊的注意力 教字注意力 查询、戒合值都来自同一个输入序列 每个位置都能和序列里所有位置直接交互 计算时,把查询和每个建作内机 除以一个和像量维度有关的缩放因子 再经过归移化,最后对职加权求和 这个缩放很重要 维度高时内机会变得很大 归移化后,几乎只有一个位置有响应 梯度会变得很小 由于所有位置可以并行计算 它比循环网络更容易在大规模数据上训练。
- OCR in interval: 注意力机制：按需回看输入 / Query、Key、Value / ）Query与每个Key算相似度→归一化权重 / 用权重对Value加权求和，得到上下文向量 / 翻译时自动对齐：苹果→apple / ·打破固定瓶颈，动态聚焦相关信息 / Transformer与自注意力 / ）Transformer：抛弃循环，所有位置并行计算 / 缩放点积注意力ScaledDot-ProductAttention / 公式：softmax(QK^T / √d k) V / 缩放因子√d k：防止点积过大、softmax 饱和 /…
- raw diagnostics: **keyword** top=304.0s score=0.098 hit1=Y hit3=Y err=0ms ; **asr** top=264.6s score=0.554 hit1=N hit3=Y err=39320ms ; **ocr** top=304.0s score=0.687 hit1=Y hit3=Y err=0ms ; **fusion** top=312.0s score=0.655 hit1=Y hit3=Y err=0ms
- rationale: 仅画面题：缩放点积注意力、softmax、√d_k 只写在第 9 页幻灯片；口播只说“自注意力/做内积/缩放因子/归一化”，未念这些术语。

## bt15 · blind_test · test · screen

- **query**: 多头注意力一共用了几个头？每个头多少维？
- screen_terms（应只出现在画面、不出现在 ASR）: ['多头注意力', '8 个头', '64 维', 'Multi-Head', '8', '64']
- **intervals_ms**: [[343480, 376200]]  (target_slide: 10)
- ASR in interval: 但依一种注意力只能关注一种关系, 一个改进是并行的做多组注意力, 把查询、件、值、分别投影到不同的子空间, 每一组独立计算注意力, 最后拼接起来,再过一层线性变换。 不同的组可以关注不同的关系, 有的偏重语法,有的偏重指代。 屏幕上给出了组数和每一组的维度,大家记一下。 这种设计增加了模型容量、计算量和原来差不多, 因为每一组的维度相应变小了。
- OCR in interval: Transformer与自注意力 / ）Transformer：抛弃循环，所有位置并行计算 / 缩放点积注意力ScaledDot-ProductAttention / 公式：softmax(QK^T / √d k) V / 缩放因子√d k：防止点积过大、softmax 饱和 / 自注意力：Q、K、√都来自同一序列 / 多头注意力 / 多头注意力Multi-HeadAttention / ·把Q、K、V投影到h组子空间，各自计算注意力 / 8个头，每个头64维（dmodel=512） / 不同头关注不同关系：语法、…
- raw diagnostics: **keyword** top=512.3s score=0.136 hit1=N hit3=Y err=136090ms ; **asr** top=146.2s score=0.547 hit1=N hit3=Y err=197290ms ; **ocr** top=344.0s score=0.718 hit1=Y hit3=Y err=0ms ; **fusion** top=344.0s score=0.682 hit1=Y hit3=Y err=0ms
- rationale: 仅画面题：多头注意力、8 个头、64 维只写在第 10 页幻灯片；口播只说“并行地做多组注意力”“每一组的维度”，未说“头”、8 或 64。

## bt16 · blind_test · test · screen

- **query**: 残差连接和层归一化组合后，子层的输出写成什么形式？
- screen_terms（应只出现在画面、不出现在 ASR）: ['残差连接', '层归一化', 'LayerNorm', 'Residual', '子层']
- **intervals_ms**: [[410800, 447320]]  (target_slide: 12)
- ASR in interval: 堆叠很多层以后,训练会变得困难。 Transformer在每个模块外面用了两个技巧。 第一,把这个模块的输入直接加到它的输出上,让信息有一条捷径可以绕过去。 反向传播时,T度能更顺畅地留回前面的层,还能保留原始输入。 第二,对于每个样本的特征维度做规遗化, 让数值保持在稳定范围,训练更快,也更不容易发散。 这两不合起来,就是屏幕上那疫情攻势。 这里的规遗化不依赖批大小,推理时和训练时一致。
- OCR in interval: 位置编码PositionalEncoding / 位置编码PositionalEncoding / 自注意力不感知顺序：打乱词序，结果几乎不变 / 用正弦与余弦两个三角函数生成固定位置向量 / 偶数维sin，奇数维cos；不同维度不同频率 / 与词向量相加后送入模型 / 残差连接与层归一化 / 残差连接ResidualConnection：输出=子层(x) / +X / 缓解梯度消失，保留原始输入信息 / 层归一化LayerNorm：对每个样本的特征维度归一化 / 稳定训练、加速收敛，不依赖批大小 / ·每个子层：…
- raw diagnostics: **keyword** top=412.0s score=0.068 hit1=Y hit3=Y err=0ms ; **asr** top=483.5s score=0.550 hit1=N hit3=Y err=36180ms ; **ocr** top=412.0s score=0.701 hit1=Y hit3=Y err=0ms ; **fusion** top=420.0s score=0.656 hit1=Y hit3=Y err=0ms
- rationale: 仅画面题：残差连接、层归一化、LayerNorm、子层只写在第 12 页幻灯片；口播只说“把这个模块的输入直接加到它的输出上”“做归一化”，未念这些词；公式只在幻灯片。

## bt17 · blind_test · test · screen

- **query**: 位置编码 Positional Encoding 用了哪两个三角函数？
- screen_terms（应只出现在画面、不出现在 ASR）: ['位置编码', 'Positional Encoding', '正弦', '余弦', '三角函数', 'sin', 'cos']
- **intervals_ms**: [[376200, 410800]]  (target_slide: 11)
- ASR in interval: 自注意力有一个天生的缺陷,它只看内容,不管顺序。 把句子的词打乱,只要每个词还在,结果几乎一样。 所以,需要额外把位置信息注入进去。 常见做法是,为每个位置准备一个固定长度的项量, 用不同频率的周期函数生成,再把它和对应位置的词、项量相加。 这样即使两个词的内容相同出现在不同位置时,表示也会不一样。 屏幕上的名称和用到的两类函数,请大家重点记一下。
- OCR in interval: 多头注意力 / 多头注意力Multi-HeadAttention / ·把Q、K、V投影到h组子空间，各自计算注意力 / 8个头，每个头64维（dmodel=512） / 不同头关注不同关系：语法、指代、位置.... / ·拼接各头输出，再做一次线性变换 / 位置编码PositionalEncoding / 位置编码PositionalEncoding / 自注意力不感知顺序：打乱词序，结果几乎不变 / 用正弦与余弦两个三角函数生成固定位置向量 / 偶数维sin，奇数维cos；不同维度不同频率 / 与词向量相加后送…
- raw diagnostics: **keyword** top=378.0s score=0.280 hit1=Y hit3=Y err=0ms ; **asr** top=414.6s score=0.516 hit1=N hit3=N err=3790ms ; **ocr** top=378.0s score=0.610 hit1=Y hit3=Y err=0ms ; **fusion** top=408.0s score=0.591 hit1=Y hit3=Y err=0ms
- rationale: 仅画面题：位置编码、Positional Encoding、正弦与余弦只写在第 11 页幻灯片；口播只说“位置信息/位置向量/周期函数”，未念这些术语或 sin/cos。

## bt18 · blind_test · test · screen

- **query**: BERT 预训练时用了哪两个任务？
- screen_terms（应只出现在画面、不出现在 ASR）: ['BERT', 'Masked LM', 'NSP', '掩码语言模型', '下一句预测']
- **intervals_ms**: [[447320, 489720]]  (target_slide: 13)
- ASR in interval: 最后来看预训练加微调的范式。 每个任务都从零训练,数据少时很难学好。 现在可以先在海量文本上预训链 让模型学会通用的语言表示 在针对具体任务微调 有一类很有代表性的模型 只用Transformer的编码器 并且同时看左右两边的上下文 预训链时有两个任务 一个是把句子里的一些词遮住 让模型根据剩下的上下文猜回来 另一个是判断两句话 是不是原本前后相连 预训训好以后 分类、问答、序列标注这些下游任务 只要在顶部加一个输出层 用少量标注数据微调就行
- OCR in interval: 残差连接与层归一化 / 残差连接ResidualConnection：输出=子层(x) / +X / 缓解梯度消失，保留原始输入信息 / 层归一化LayerNorm：对每个样本的特征维度归一化 / 稳定训练、加速收敛，不依赖批大小 / ·每个子层：LayerNorm(x +Sublayer(x) / 预训练与微调：BERT / BERT：双向Transformer编码器 / 预训练+微调：通用表示→下游任务 / 掩码语言模型MaskedLM：遮住部分词，根据上下文还 / 原 / ：下一句预测NSP：判断两句话是否前…
- raw diagnostics: **keyword** top=468.0s score=0.211 hit1=Y hit3=Y err=0ms ; **asr** top=468.0s score=0.662 hit1=Y hit3=Y err=0ms ; **ocr** top=448.0s score=0.589 hit1=Y hit3=Y err=0ms ; **fusion** top=468.0s score=0.647 hit1=Y hit3=Y err=0ms
- rationale: 仅画面题：BERT、Masked LM、NSP、掩码语言模型、下一句预测只写在第 13 页幻灯片；口播只说“有一类很有代表性的模型”“把词遮住猜回来”“判断两句话是否前后相连”。

## bt19 · blind_test · test · mixed

- **query**: 老师说的那个由总文档数和包含该词的文档数算出来的权重，屏幕上的公式怎么写？
- **intervals_ms**: [[98640, 139120]]  (target_slide: 4)
- ASR in interval: 词带的问题是,所有词一是同人, 项的、是、了这种常见的词, 反而可能占很高的评词。 一个经典改进,是词评与逆文档频率的结合, 一个词在当前文档里出现的越多,它越重要。 但如果它在很多文档里都出现,说明太普通, 权重就该降下来。 把两部分相乘,就得到每个词的权重在拼成相量。 计算时,逆文档频率,用总文档数, 除以包含该词的文档数,再取对数, 屏幕上给出了公式和算力。 这样处理后,常见虚词被压低,有代表性的词被凸显出来。
- OCR in interval: 词袋模型：只数词，不看顺序 / ）句子→词频向量：维度=词表大小 / ）每一维=该词在句中出现的次数 / ）优点：简单、可解释、训练快 / 缺点：忽略词序与上下文；向量很稀疏 / ）例：猫追狗与狗追猫的词袋向量相同 / TF-IDF：给重要的词加权 / ·TF：词在当前文档中出现的频率 / TF-IDF = TF x IDF / IDF=log(N /df)：越少见的词越有区分度 / 例：log(1000 / 10) = log 100 / ）常见虚词（的、是、了）权重被压低
- raw diagnostics: **keyword** top=127.6s score=0.171 hit1=Y hit3=Y err=0ms ; **asr** top=127.6s score=0.645 hit1=Y hit3=Y err=0ms ; **ocr** top=100.0s score=0.602 hit1=Y hit3=Y err=0ms ; **fusion** top=127.6s score=0.637 hit1=Y hit3=Y err=0ms
- rationale: 口播说“逆文档频率用总文档数除以包含该词的文档数，再取对数”，公式 IDF = log(N / df) 只写在幻灯片；需口播定位 + 画面读公式。

## bt20 · blind_test · test · mixed

- **query**: 老师说的用上下文预测中心词、以及反过来用中心词预测上下文，屏幕上分别给这两种任务起了什么名字？
- **intervals_ms**: [[139120, 181200]]  (target_slide: 5)
- ASR in interval: 只靠词评,仍然不知道词与词之间的语异关系。 此相量的想法是,把每个词 映射成一个几十到几百维的 绸密相量,让意思相近的词 在空间里靠得很近。 依据是分布式的假设 经常出现在相似上下文里的词, 意思往往也相近。 训练时,通常有两种任务, 一种是用窗口里的上下文, 去预测中心词, 另一种是用中心词 去预测它周围的词。 两种方式都在大量无标注文本上, 自監督学习,得到的象量还能支持类比运算。 屏幕上给出了这类方法的名称和两种任务的名字。
- OCR in interval: TF-IDF：给重要的词加权 / ·TF：词在当前文档中出现的频率 / TF-IDF = TF x IDF / IDF=log(N /df)：越少见的词越有区分度 / 例：log(1000 / 10) = log 100 / ）常见虚词（的、是、了）权重被压低 / 词向量与Word2Vec / Word2Vec：把词映射为稠密向量 / 分布式假设：上下文相似的词，语义相近 / CBOW：用上下文预测中心词 / Skip-gram：用中心词预测上下文 / 可做类比：king － man + woman  queen
- raw diagnostics: **keyword** top=176.0s score=0.109 hit1=Y hit3=Y err=0ms ; **asr** top=163.8s score=0.644 hit1=Y hit3=Y err=0ms ; **ocr** top=140.0s score=0.611 hit1=Y hit3=Y err=0ms ; **fusion** top=163.8s score=0.637 hit1=Y hit3=Y err=0ms
- rationale: 口播描述了两种训练任务但未说名字；CBOW 与 Skip-gram 只写在第 5 页幻灯片。

## bt21 · blind_test · test · mixed

- **query**: 老师说的那种按顺序逐词读取的网络，屏幕上列出了哪三个门？
- **intervals_ms**: [[181200, 224320]]  (target_slide: 6)
- ASR in interval: 此代和此象量都没有真正处理顺序。 徐环神经网络按顺序一个词一个词的读, 每一步把当前输入和上一步的隐藏状态结合, 得到新的状态再传给下一步。 这个隐藏状态就像不断更新的记忆可以携带上文。 可是序列異常,誤差反向傳播要經過很多步,容易出現T度消失或者爆炸,模型就很難記住很早之前的內容。 長短期記憶網絡對此做了改進,它已入幾個門控單元,分別決定,忘掉多少就信息,寫入多少新信息,輸出多少當前狀 態。 但它仍然要逐步計算,序列比較慢。
- OCR in interval: 词向量与Word2Vec / Word2Vec：把词映射为稠密向量 / 分布式假设：上下文相似的词，语义相近 / CBOW：用上下文预测中心词 / Skip-gram：用中心词预测上下文 / 可做类比：king － man + woman  queen / 循环神经网络RNN与LSTM / ·RNN：按顺序读入，隐藏状态传递上文 / 长序列→梯度消失／梯度爆炸 / LSTM长短期记忆网络 / ，遗忘门、输入门、输出门，控制信息流 / ·缓解长距离依赖，但仍需逐步计算、训练较慢
- raw diagnostics: **keyword** top=130.4s score=0.086 hit1=N hit3=Y err=50790ms ; **asr** top=185.1s score=0.556 hit1=Y hit3=Y err=0ms ; **ocr** top=182.0s score=0.530 hit1=Y hit3=Y err=0ms ; **fusion** top=185.1s score=0.550 hit1=Y hit3=Y err=0ms
- rationale: 口播说“按顺序一个词一个词地读”“几个门控单元，分别决定忘掉、写入、输出”，但未说门名；遗忘门、输入门、输出门只写在第 6 页幻灯片。

## bt22 · blind_test · test · mixed

- **query**: 老师说的编码器压缩出来的固定长度向量，屏幕上把它称作什么瓶颈？
- **intervals_ms**: [[224320, 264320]]  (target_slide: 7)
- ASR in interval: 把循环网络串起来,就能做序列到序列的任务, 比如机器翻译、文本摘要和对话。 模型有一个编码器和一个解码器编码器先把输入的整句话读进去, 压缩成一个固定长度的上下文项量。 解码器再从这个项量出发,一个词一个词的生成输出。 这里有一个明显的瓶颈,不管输入五个词还是五十个词, 都要挤进同一个项量。 长句子的信息难免丢失。 而且,解码器每一步都依赖上一步的输出。 为了在解码时能回看输入的各个位置,研究者加入了注意力机制。
- OCR in interval: 循环神经网络RNN与LSTM / ·RNN：按顺序读入，隐藏状态传递上文 / 长序列→梯度消失／梯度爆炸 / LSTM长短期记忆网络 / ，遗忘门、输入门、输出门，控制信息流 / ·缓解长距离依赖，但仍需逐步计算、训练较慢 / Seq2Seq：编码器与解码器 / ·输入序列→编码器→上下文向量→解码器→输出序列 / 应用：机器翻译、文本摘要、对话 / 固定长度上下文向量=信息瓶颈 / 解码器自回归：每一步依赖上一步的输出 / ·注意力机制由此诞生：解码时回看输入
- raw diagnostics: **keyword** top=237.4s score=0.098 hit1=Y hit3=Y err=0ms ; **asr** top=237.4s score=0.612 hit1=Y hit3=Y err=0ms ; **ocr** top=226.0s score=0.525 hit1=Y hit3=Y err=0ms ; **fusion** top=237.4s score=0.594 hit1=Y hit3=Y err=0ms
- rationale: 口播说“压缩成一个固定长度的上下文向量”“有一个明显的瓶颈”；“信息瓶颈”只写在第 7 页幻灯片。

## bt23 · blind_test · test · mixed

- **query**: 老师说的用权重对值做加权求和时，屏幕上把查询、键、值写成了哪三个英文词？
- **intervals_ms**: [[264320, 303960]]  (target_slide: 8)
- ASR in interval: 注意力机制的直觉很自然,解码器生成每一个词时,不应该只看一个固定的项量,而是应该回看输入序列,把注意力放在当前最 相关的位置。 具体做的时候,当前状态会生成一个查询,输入里的每个位置都提供建核质。 查詢和每個見算相似度 經過規矣化得到一組權重 再用這些權重對職做加權求和 就得到這一步的上下文象量 比如翻譯時 生成蘋果的英文 權重會集中在對應的那個詞上 信息瓶頸就這樣被打破了 模型可以動態的聚焦輸入的不同部分
- OCR in interval: Seq2Seq：编码器与解码器 / ·输入序列→编码器→上下文向量→解码器→输出序列 / 应用：机器翻译、文本摘要、对话 / 固定长度上下文向量=信息瓶颈 / 解码器自回归：每一步依赖上一步的输出 / ·注意力机制由此诞生：解码时回看输入 / 注意力机制：按需回看输入 / Query、Key、Value / ）Query与每个Key算相似度→归一化权重 / 用权重对Value加权求和，得到上下文向量 / 翻译时自动对齐：苹果→apple / ·打破固定瓶颈，动态聚焦相关信息
- raw diagnostics: **keyword** top=349.6s score=0.080 hit1=N hit3=Y err=45630ms ; **asr** top=286.4s score=0.626 hit1=Y hit3=Y err=0ms ; **ocr** top=266.0s score=0.631 hit1=Y hit3=Y err=0ms ; **fusion** top=276.0s score=0.630 hit1=Y hit3=Y err=0ms
- rationale: 口播说“查询、键和值”“对值做加权求和”，但只用了中文；Query、Key、Value 只写在第 8 页幻灯片。

## bt24 · blind_test · test · mixed

- **query**: 老师说的那条让信息和梯度直接绕过去的捷径，屏幕上把它叫什么？
- **intervals_ms**: [[410800, 447320]]  (target_slide: 12)
- ASR in interval: 堆叠很多层以后,训练会变得困难。 Transformer在每个模块外面用了两个技巧。 第一,把这个模块的输入直接加到它的输出上,让信息有一条捷径可以绕过去。 反向传播时,T度能更顺畅地留回前面的层,还能保留原始输入。 第二,对于每个样本的特征维度做规遗化, 让数值保持在稳定范围,训练更快,也更不容易发散。 这两不合起来,就是屏幕上那疫情攻势。 这里的规遗化不依赖批大小,推理时和训练时一致。
- OCR in interval: 位置编码PositionalEncoding / 位置编码PositionalEncoding / 自注意力不感知顺序：打乱词序，结果几乎不变 / 用正弦与余弦两个三角函数生成固定位置向量 / 偶数维sin，奇数维cos；不同维度不同频率 / 与词向量相加后送入模型 / 残差连接与层归一化 / 残差连接ResidualConnection：输出=子层(x) / +X / 缓解梯度消失，保留原始输入信息 / 层归一化LayerNorm：对每个样本的特征维度归一化 / 稳定训练、加速收敛，不依赖批大小 / ·每个子层：…
- raw diagnostics: **keyword** top=418.2s score=0.107 hit1=Y hit3=Y err=0ms ; **asr** top=418.2s score=0.602 hit1=Y hit3=Y err=0ms ; **ocr** top=182.0s score=0.501 hit1=N hit3=Y err=228800ms ; **fusion** top=418.2s score=0.575 hit1=Y hit3=Y err=0ms
- rationale: 口播说“让信息有一条捷径可以绕过去，反向传播时梯度能更顺畅地流回前面的层”；“残差连接 Residual Connection”只写在第 12 页幻灯片。

## bt25 · blind_test · test · absent

- **query**: 学校游泳馆周末开放到几点？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** top=146.2s score=0.045 (no-answer) ; **asr** top=479.2s score=0.400 (no-answer) | top3 scores 0.400,0.387,0.364 ; **ocr** top=448.0s score=0.253 (no-answer) | top3 scores 0.253,0.252,0.245 ; **fusion** top=479.2s score=0.370 (no-answer) | top3 scores 0.370,0.360,0.338
- rationale: 片中只讲 NLP 文本表示与注意力，没有游泳馆开放时间，且不使用片中术语。

## bt26 · blind_test · test · absent

- **query**: 课程期末报告的截止日期是哪一天？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** empty ; **asr** top=491.8s score=0.412 (no-answer) | top3 scores 0.412,0.411,0.407 ; **ocr** top=0.0s score=0.351 (no-answer) | top3 scores 0.351,0.332,0.321 ; **fusion** top=491.8s score=0.394 (no-answer) | top3 scores 0.394,0.390,0.380
- rationale: 片中没有课程报告或截止日期信息，且不使用片中术语。

## bt27 · blind_test · test · absent

- **query**: 校车从东门到火车站要多久？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** empty ; **asr** top=220.0s score=0.361 (no-answer) | top3 scores 0.361,0.350,0.343 ; **ocr** top=182.0s score=0.325 (no-answer) | top3 scores 0.325,0.316,0.249 ; **fusion** top=220.0s score=0.353 (no-answer) | top3 scores 0.353,0.333,0.327
- rationale: 片中没有校车或交通信息，且不使用片中术语。

## bt28 · blind_test · test · absent

- **query**: 图书馆借的书过期了要交多少罚款？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** top=71.2s score=0.028 (no-answer) | top3 scores 0.028,0.016 ; **asr** top=209.2s score=0.437 (no-answer) | top3 scores 0.437,0.436,0.430 ; **ocr** top=0.0s score=0.359 (no-answer) | top3 scores 0.359,0.333,0.321 ; **fusion** top=124.5s score=0.408 (no-answer) | top3 scores 0.408,0.406,0.406
- rationale: 片中没有图书馆借阅或罚款信息，且不使用片中术语。

## bt29 · blind_test · test · absent

- **query**: 这学期线性代数课在哪个教室上课？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** top=355.5s score=0.034 (no-answer) | top3 scores 0.034,0.009 ; **asr** top=393.3s score=0.441 (no-answer) | top3 scores 0.441,0.385,0.379 ; **ocr** top=0.0s score=0.367 (no-answer) | top3 scores 0.367,0.350,0.332 ; **fusion** top=393.3s score=0.423 (no-answer) | top3 scores 0.423,0.366,0.360
- rationale: 片中没有课程教室信息，且不使用片中术语。

## bt30 · blind_test · test · absent

- **query**: 校园卡丢了应该去哪个办公室补办？
- **intervals_ms**: []  (target_slide: None)
- ASR in interval: —
- OCR in interval: —
- raw diagnostics: **keyword** top=12.3s score=0.027 (no-answer) | top3 scores 0.027,0.015 ; **asr** top=86.2s score=0.386 (no-answer) | top3 scores 0.386,0.384,0.383 ; **ocr** top=412.0s score=0.326 (no-answer) | top3 scores 0.326,0.314,0.303 ; **fusion** top=209.2s score=0.370 (no-answer) | top3 scores 0.370,0.359,0.358
- rationale: 片中没有校园卡补办信息，且不使用片中术语。

## 汇总

| id | video | split | type | query | intervals | 标注 | fusion 未加阈值诊断 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| q01 | demo | dev | screen | Early Stopping | 1 | Y | top=48.0s score=0.521 hit1=Y hit3=Y err=0ms |
| q02 | demo | dev | paraphrase | 为什么训练效果变好，换一批数据反而差了 | 1 | Y | top=20.4s score=0.669 hit1=Y hit3=Y err=0ms |
| q03 | demo | dev | exact | 一批样本留出来，不参与训练 | 1 | Y | top=0.1s score=0.715 hit1=Y hit3=Y err=0ms |
| q04 | demo | dev | screen | 哪一页显示耐心值 5 | 1 | Y | top=48.0s score=0.542 hit1=Y hit3=Y err=0ms |
| q05 | demo | dev | mixed | 在哪里提示记下早停方法的英文名称和参数 | 1 | Y | top=48.0s score=0.640 hit1=Y hit3=Y err=0ms |
| q06 | demo | dev | paraphrase | 模型没再提升时应该保留哪一版 | 1 | Y | top=6.0s score=0.620 hit1=N hit3=Y err=59000ms |
| q07 | demo | dev | absent | 校园停车费是多少 | 0 | Y | top=48.0s score=0.371 (no-answer) | top3 scores 0.371,0.325,0.305 |
| q08 | demo | dev | absent | 期末考场安排在哪栋教学楼 | 0 | Y | top=72.0s score=0.331 (no-answer) | top3 scores 0.331,0.303,0.299 |
| lm01 | lecture_main | dev | exact | 训练误差持续下降，而验证误差先降后升 | 1 | Y | top=136.4s score=0.709 hit1=Y hit3=Y err=0ms |
| lm02 | lecture_main | dev | exact | 验证损失连续若干轮都没有再下降 | 1 | ⚠ | top=256.8s score=0.816 hit1=Y hit3=Y err=0ms |
| lm03 | lecture_main | dev | exact | 测试集只能用一次 | 1 | ⚠ | top=708.0s score=0.607 hit1=Y hit3=Y err=0ms |
| lm04 | lecture_main | dev | paraphrase | 训练集上很准的模型，为什么换一批新数据就不行了？ | 1 | Y | top=699.5s score=0.693 hit1=N hit3=N err=554610ms |
| lm05 | lecture_main | dev | paraphrase | 想让模型自动挑出真正有用的特征，可以加哪种惩罚项？ | 1 | Y | top=18.0s score=0.565 hit1=N hit3=N err=330800ms |
| lm06 | lecture_main | dev | paraphrase | 训练样本不够多时，怎样用已有的数据变出更多样本？ | 1 | Y | top=470.9s score=0.718 hit1=Y hit3=Y err=0ms |
| lm07 | lecture_main | dev | screen | 课件里把 Early Stopping 的耐心值设成了几轮？ | 1 | Y | top=258.0s score=0.585 hit1=Y hit3=Y err=0ms |
| lm08 | lecture_main | dev | screen | Dropout 的丢弃率 p 取了多少？ | 1 | Y | top=408.0s score=0.564 hit1=Y hit3=Y err=0ms |
| lm09 | lecture_main | dev | screen | Batch Normalization 一般放在网络的什么位置？ | 1 | Y | top=523.0s score=0.493 hit1=Y hit3=Y err=0ms |
| lm10 | lecture_main | dev | mixed | 老师说的在损失里加参数平方和的那个惩罚项，屏幕上给的 λ 是多少？ | 1 | Y | top=301.1s score=0.658 hit1=Y hit3=Y err=0ms |
| lm11 | lecture_main | dev | mixed | 老师提到先预热再按余弦下降，屏幕上给的这个调度方法英文名是什么？ | 1 | Y | top=617.4s score=0.681 hit1=Y hit3=Y err=0ms |
| lm12 | lecture_main | dev | mixed | 老师说的那个把精确率和召回率合起来的指标，屏幕上的公式怎么写？ | 1 | Y | top=682.1s score=0.704 hit1=Y hit3=Y err=0ms |
| lm13 | lecture_main | dev | absent | 食堂中午几点开始供应午饭？ | 0 | Y | top=725.2s score=0.354 (no-answer) | top3 scores 0.354,0.348,0.334 |
| lm14 | lecture_main | dev | absent | 学校图书馆周末几点闭馆？ | 0 | Y | top=584.6s score=0.413 (no-answer) | top3 scores 0.413,0.397,0.394 |
| lm15 | lecture_main | dev | absent | 校园网密码忘了应该去哪里重置？ | 0 | Y | top=554.6s score=0.483 (no-answer) | top3 scores 0.483,0.461,0.452 |
| lm16 | lecture_main | dev | absent | 这学期期中考试的考场安排在哪栋教学楼？ | 0 | Y | top=584.6s score=0.397 (no-answer) | top3 scores 0.397,0.391,0.387 |
| bt01 | blind_test | test | exact | 意思相近的词，向量也应该相近 | 1 | Y | top=12.3s score=0.776 hit1=Y hit3=Y err=0ms |
| bt02 | blind_test | test | exact | 只统计每个词出现了多少次 | 1 | ⚠ | top=71.2s score=0.611 hit1=Y hit3=Y err=0ms |
| bt03 | blind_test | test | exact | 编码器先把输入的整句话读进去 | 1 | Y | top=231.7s score=0.690 hit1=Y hit3=Y err=0ms |
| bt04 | blind_test | test | exact | 查询和每个键算相似度 | 1 | ⚠ | top=281.8s score=0.687 hit1=Y hit3=Y err=0ms |
| bt05 | blind_test | test | exact | 把句子的词打乱，只要每个词还在，结果几乎一样 | 1 | Y | top=381.3s score=0.807 hit1=Y hit3=Y err=0ms |
| bt06 | blind_test | test | exact | 预训练加微调的范式，把大规模语料上学到的语言知识迁移到下游任务 | 1 | ⚠ | top=447.8s score=0.673 hit1=N hit3=Y err=41940ms |
| bt07 | blind_test | test | paraphrase | 分词切得太粗或者太细，各会带来什么问题？ | 1 | Y | top=38.2s score=0.689 hit1=Y hit3=Y err=0ms |
| bt08 | blind_test | test | paraphrase | 一个词在很多篇文档里都出现，为什么它的权重反而要降低？ | 1 | Y | top=110.4s score=0.659 hit1=Y hit3=Y err=0ms |
| bt09 | blind_test | test | paraphrase | 循环网络为什么记不住很早之前出现的信息？ | 1 | Y | top=504.8s score=0.628 hit1=N hit3=Y err=280510ms |
| bt10 | blind_test | test | paraphrase | Transformer 为什么能一次并行处理整个序列？ | 1 | Y | top=414.6s score=0.579 hit1=N hit3=Y err=71110ms |
| bt11 | blind_test | test | paraphrase | 同时做多组注意力，比只做一组好在哪里？ | 1 | Y | top=346.8s score=0.684 hit1=Y hit3=Y err=0ms |
| bt12 | blind_test | test | paraphrase | 为什么现在通常先在海量文本上训练，再针对具体任务调整？ | 1 | Y | top=453.8s score=0.596 hit1=Y hit3=Y err=0ms |
| bt13 | blind_test | test | screen | BPE 是为了解决什么问题？ | 1 | Y | top=257.7s score=0.426 hit1=N hit3=Y err=190320ms |
| bt14 | blind_test | test | screen | 缩放点积注意力里，softmax 之前要先除以什么？ | 1 | Y | top=312.0s score=0.655 hit1=Y hit3=Y err=0ms |
| bt15 | blind_test | test | screen | 多头注意力一共用了几个头？每个头多少维？ | 1 | Y | top=344.0s score=0.682 hit1=Y hit3=Y err=0ms |
| bt16 | blind_test | test | screen | 残差连接和层归一化组合后，子层的输出写成什么形式？ | 1 | Y | top=420.0s score=0.656 hit1=Y hit3=Y err=0ms |
| bt17 | blind_test | test | screen | 位置编码 Positional Encoding 用了哪两个三角函数 | 1 | Y | top=408.0s score=0.591 hit1=Y hit3=Y err=0ms |
| bt18 | blind_test | test | screen | BERT 预训练时用了哪两个任务？ | 1 | Y | top=468.0s score=0.647 hit1=Y hit3=Y err=0ms |
| bt19 | blind_test | test | mixed | 老师说的那个由总文档数和包含该词的文档数算出来的权重，屏幕上的公式怎 | 1 | Y | top=127.6s score=0.637 hit1=Y hit3=Y err=0ms |
| bt20 | blind_test | test | mixed | 老师说的用上下文预测中心词、以及反过来用中心词预测上下文，屏幕上分别 | 1 | Y | top=163.8s score=0.637 hit1=Y hit3=Y err=0ms |
| bt21 | blind_test | test | mixed | 老师说的那种按顺序逐词读取的网络，屏幕上列出了哪三个门？ | 1 | Y | top=185.1s score=0.550 hit1=Y hit3=Y err=0ms |
| bt22 | blind_test | test | mixed | 老师说的编码器压缩出来的固定长度向量，屏幕上把它称作什么瓶颈？ | 1 | Y | top=237.4s score=0.594 hit1=Y hit3=Y err=0ms |
| bt23 | blind_test | test | mixed | 老师说的用权重对值做加权求和时，屏幕上把查询、键、值写成了哪三个英文 | 1 | Y | top=276.0s score=0.630 hit1=Y hit3=Y err=0ms |
| bt24 | blind_test | test | mixed | 老师说的那条让信息和梯度直接绕过去的捷径，屏幕上把它叫什么？ | 1 | Y | top=418.2s score=0.575 hit1=Y hit3=Y err=0ms |
| bt25 | blind_test | test | absent | 学校游泳馆周末开放到几点？ | 0 | Y | top=479.2s score=0.370 (no-answer) | top3 scores 0.370,0.360,0.338 |
| bt26 | blind_test | test | absent | 课程期末报告的截止日期是哪一天？ | 0 | Y | top=491.8s score=0.394 (no-answer) | top3 scores 0.394,0.390,0.380 |
| bt27 | blind_test | test | absent | 校车从东门到火车站要多久？ | 0 | Y | top=220.0s score=0.353 (no-answer) | top3 scores 0.353,0.333,0.327 |
| bt28 | blind_test | test | absent | 图书馆借的书过期了要交多少罚款？ | 0 | Y | top=124.5s score=0.408 (no-answer) | top3 scores 0.408,0.406,0.406 |
| bt29 | blind_test | test | absent | 这学期线性代数课在哪个教室上课？ | 0 | Y | top=393.3s score=0.423 (no-answer) | top3 scores 0.423,0.366,0.360 |
| bt30 | blind_test | test | absent | 校园卡丢了应该去哪个办公室补办？ | 0 | Y | top=209.2s score=0.370 (no-answer) | top3 scores 0.370,0.359,0.358 |

**flags: 5**
- lm02: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.93），请核对 ASR 转写误差或改 query
- lm03: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.86），请核对 ASR 转写误差或改 query
- bt02: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.82），请核对 ASR 转写误差或改 query
- bt04: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.67），请核对 ASR 转写误差或改 query
- bt06: exact 原句未在 ASR 中逐字出现（目标区间 ASR 二元组覆盖率 0.77），请核对 ASR 转写误差或改 query
