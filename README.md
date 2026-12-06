# 鸡公山智能导览与旅游数据分析

基于 Flask 的景区导览与旅游数据分析项目，将消费预测、客流模拟、路线推荐、AI 问答和视频展示组织为可独立访问的功能模块。

![项目入口](docs/screenshots/overview.png)

| 景点与客流模拟 | 游客消费预测 |
| --- | --- |
| ![景点导览](docs/screenshots/crowd.png) | ![消费预测](docs/screenshots/consumption.png) |

截图来自本地实际运行的源码。客流为规则模拟；消费预测使用仓库样例 CSV，不代表景区生产数据或已验证的商业预测能力。

## 功能与实现

| 模块 | 实现 |
| --- | --- |
| 游客消费预测 | 随机森林，输入同行人数、出行类型与停留时间等特征 |
| 数据分析 | Matplotlib 生成职业、月份和消费分布图表 |
| 景点导览 | 景点容量、位置、拥堵状态、步行与观光车时间 |
| 路线推荐 | 结合距离、热度和模拟拥堵程度计算路线 |
| AI 问答 | Coze 流式接口，凭据从环境变量读取 |
| 图文与视频 | 项目提供的故事图片与两段示例视频 |

## 启动

建议 Python 3.11，在项目根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe app.py
```

打开 <http://127.0.0.1:5100/>。首次启动从 `data/consumption.csv` 训练模型和全部编码器，保存到被 Git 忽略的 `runtime/`，无需下载旧版 pickle 文件。

| 页面 | 路径 |
| --- | --- |
| 功能入口 | `/` |
| 消费预测与图表 | `/consumption/` |
| 客流与路线推荐 | `/crowd/` |
| AI 问答 | `/guide/` |
| 图文视频 | `/video/` |

使用 AI 问答需在 `.env` 设置自己的 `COZE_API_TOKEN` 与 `COZE_BOT_ID`。未配置时页面仍可打开，问答接口会返回配置提示。

## 代码结构

```text
app.py                 统一入口与 WSGI 模块挂载
modules/consumption.py 随机森林训练、预测及图表
modules/crowd.py       模拟客流与路线算法
modules/guide.py       Coze 流式问答接口
modules/video.py       图文视频展示
templates/            页面模板
static/               图片和示例视频
data/consumption.csv  样例数据
tests/                路由、模型训练及配置回归测试
```

前端使用 HTML、CSS 和原生 JavaScript。各模块通过同一端口访问，模板和素材路径基于项目目录，避免依赖启动时的工作目录。

## 验证

```powershell
python -m unittest discover -s tests -v
```

覆盖统一入口的五个页面、子模块 API/素材路径、无 Coze 配置的错误响应，以及模型/编码器初始化与预测。[验证说明](docs/verification.md)。

## 后续计划

- 接入真实客流来源，建立可重复的离线评估。
- 为预测模型补充基线比较、误差指标和数据说明。
- 完善模块间统一导航和接口约定。

仓库不包含访问令牌、原预测历史或旧模型缓存。项目素材来自本机提供的项目文件，复用前需核对相应授权范围。
