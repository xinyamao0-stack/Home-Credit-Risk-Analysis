# Home Credit 消费信贷申请风险分析

使用 PostgreSQL 和 Tableau 分析 Home Credit 竞赛数据中的还款困难标签。项目比较历史申请拒绝记录与年金收入比分组中的标签比例。

<img width="600" height="400" alt="信贷风险分析表" src="https://github.com/user-attachments/assets/0d0730a2-de92-49f1-9835-23f4cec1e2ee" />


## 主要发现

- 全部 307,511 条有标签申请中，24,825 条为还款困难标签，比例为 8.07%。
- 有历史拒绝记录组的标签比例为 10.32%，比有历史申请但未被拒绝组的 7.07% 高 3.25 个百分点。
- 在四个年金收入比区间内，有拒绝记录组均较高，差距为 3.13–4.48 个百分点。差距最大的是 ≥30% 区间，比例为 11.58% 与 7.10%。

结论描述竞赛样本中的关联。年金收入比为 `AMT_ANNUITY / AMT_INCOME_TOTAL`。看板顶部基于完整申请样本，柱图基于已匹配历史申请且年金收入比有效的样本。

## 数据与对账

使用当前申请、历史申请及外部征信三张表。两张历史表分别按 `SK_ID_CURR` 聚合，再左连接申请主表。关联后仍有 307,511 个唯一申请 ID 和 24,825 个正标签。历史申请匹配 291,057 条，征信匹配 263,491 条。历史未匹配与历史拒绝次数为零分别保留。

## 复现

1. 从 Kaggle 获取并解压 `application_train.csv`、`previous_application.csv` 和 `bureau.csv`。 [Home Credit Default Risk 数据页](https://www.kaggle.com/competitions/home-credit-default-risk/data)
2. 在项目目录运行 `python prepare_data.py "原始CSV目录" "导出目录"`。脚本生成三份用于导入的精简 CSV。
3. 在 PostgreSQL 新建数据库 `home_credit`，运行 `01_schema.sql`。在 pgAdmin 按同名表导入三份 `_qc.csv`，选择 CSV、UTF8、逗号和 Header。保留默认空值设置。
4. 运行 `02_analysis.sql`。它建立分析视图并输出表级对账、关联对账、全样本指标、历史拒绝分组、年金收入比分组和交叉分组结果。
5. `risk_overview.csv` 和 `risk_by_annuity_and_history.csv` 是看板使用的聚合数据，可在 Tableau 中打开。

## PySpark 本地复现

使用 Python 3.11 或 3.12、Java 17 和 PySpark 4.0.1。此步骤读取复现章节生成的三份 QC CSV，分别聚合两张历史表，再左连接申请主表。脚本检查主表行数、唯一申请 ID 数、正标签数和历史覆盖数，并逐组比对 PostgreSQL 导出的八组申请数、正标签数与标签比例。

```powershell
python -m pip install pyspark==4.0.1
python spark_analysis.py "导出目录"
```

在项目根目录运行以上命令。默认对账文件为 `risk_by_annuity_and_history.csv`，也可通过 `--reference` 指定同口径的 PostgreSQL 导出文件。

使用 PySpark 4.0.1 本地模式和 Java 17 验证通过。关联结果为 307,511 条唯一申请、24,825 条正标签，八组对账结果均与 PostgreSQL 导出一致。
