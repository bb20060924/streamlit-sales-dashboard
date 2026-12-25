# 📊 销售数据洞察仪表盘

一个用 **Streamlit + Plotly** 构建的多视图数据分析 Web 应用，可直接运行在 Streamlit Community Cloud 上。

## 功能

| 视图 | 内容 |
| --- | --- |
| 总览 | 销售额 / 销量 / 客单价 / 客户数四项核心指标（含环比）、月度销售额面积图、品类占比环形图、地区销售排行、品类 × 地区热力图 |
| 趋势分析 | 销量与 3 月移动平均、销售额环比增速柱状图、月度明细表 |
| 结构对比 | 品类 × 地区分组柱状图、占比热力图、平均单价与销量气泡散点 |
| 明细数据 | 多维筛选、排序、逐行浏览，一键导出 UTF-8 BOM 编码的 CSV |

侧边栏支持统计区间（月份滑动选择）、地区、品类多条件联动筛选，全站通过 `@st.cache_data` 缓存数据。

## 项目结构

```
streamlit-dashboard/
├── app.py                  # 应用主文件（单文件应用）
├── requirements.txt        # 依赖
├── .streamlit/config.toml  # 主题与服务器配置
└── README.md
```

## 本地运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 http://localhost:8501 即可。

## 数据说明

数据由固定随机种子（`20261224`）在 `load_data()` 中生成，覆盖 2024-01 至 2026-12 的 5 个地区 × 6 个品类月度记录，包含长期增长趋势、年度季节性与 618/双 11 促销峰值，无需任何外部数据源或网络请求，保证每次运行结果一致。

## 部署到 Streamlit Community Cloud

1. 把本目录推送到 GitHub 公开仓库；
2. 打开 <https://share.streamlit.io>，用 GitHub 账号登录；
3. 点击 **Create app** → 选择仓库与分支，主文件填 `app.py`；
4. 点击 **Deploy**，等待构建完成后即可获得 `https://<应用名>.streamlit.app` 域名。
