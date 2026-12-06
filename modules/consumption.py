from pathlib import Path
from flask import Flask, render_template_string, request, jsonify
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
import joblib
import base64
from io import BytesIO
import os
import json
from datetime import datetime
import logging
from functools import lru_cache

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化Flask应用
app = Flask(__name__)

# 配置文件
ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime"
RUNTIME.mkdir(exist_ok=True)
CONFIG = {
    "HISTORY_FILE": str(RUNTIME / "prediction_history.json"),
    "MODEL_FILES": {
        "model": str(RUNTIME / "consumption_model.pkl"),
        "occupation_encoder": str(RUNTIME / "le_occupation.pkl"),
        "month_encoder": str(RUNTIME / "le_month.pkl"),
        "type_encoder": str(RUNTIME / "le_type.pkl"),
    },
    "DATA_FILE": str(ROOT / "data/consumption.csv"),
    "PORT": 5100,
}


class ConsumptionPredictor:
    """消费预测器类"""

    def __init__(self):
        self.model = None
        self.encoders = {}
        self.is_trained = False

    def load_or_train_model(self):
        """加载或训练模型"""
        try:
            # 尝试加载已保存的模型和编码器
            self.model = joblib.load(CONFIG['MODEL_FILES']['model'])
            self.encoders['occupation'] = joblib.load(CONFIG['MODEL_FILES']['occupation_encoder'])
            self.encoders['month'] = joblib.load(CONFIG['MODEL_FILES']['month_encoder'])
            self.encoders['type'] = joblib.load(CONFIG['MODEL_FILES']['type_encoder'])
            self.is_trained = True
            logger.info("模型加载成功")
        except FileNotFoundError:
            logger.info("未找到模型文件，开始训练新模型...")
            self.train_model()

    def train_model(self):
        """训练新模型"""
        try:
            df = pd.read_csv(CONFIG['DATA_FILE'])

            # 数据预处理
            self.encoders['occupation'] = LabelEncoder()
            self.encoders['month'] = LabelEncoder()
            self.encoders['type'] = LabelEncoder()

            df['职业_编码'] = self.encoders['occupation'].fit_transform(df['职业'])
            df['旅游月份_编码'] = self.encoders['month'].fit_transform(df['旅游月份'])
            df['出行类型_编码'] = self.encoders['type'].fit_transform(df['出行类型'])

            # 特征和目标变量
            X = df[['同行人数', '男生人数', '女生人数', '职业_编码', '旅游天数', '旅游月份_编码', '出行类型_编码']]
            y = df['总消费额(元)']

            # 划分训练测试集
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

            # 训练模型
            self.model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
            self.model.fit(X_train, y_train)

            # 保存模型
            joblib.dump(self.model, CONFIG['MODEL_FILES']['model'])
            joblib.dump(self.encoders['occupation'], CONFIG['MODEL_FILES']['occupation_encoder'])
            joblib.dump(self.encoders['month'], CONFIG['MODEL_FILES']['month_encoder'])
            joblib.dump(self.encoders['type'], CONFIG['MODEL_FILES']['type_encoder'])

            self.is_trained = True
            logger.info("模型训练完成并保存")

        except Exception as e:
            logger.error(f"模型训练失败: {str(e)}")
            raise

    def predict(self, input_data):
        """进行预测"""
        if not self.is_trained:
            raise ValueError("模型未训练")

        # 数据编码
        try:
            occupation_code = self.encoders['occupation'].transform([input_data['occupation']])[0]
            month_code = self.encoders['month'].transform([input_data['travel_month']])[0]
            type_code = self.encoders['type'].transform([input_data['travel_type']])[0]

            # 构建特征
            features = pd.DataFrame([[
                input_data['tourist_count'],
                input_data['male_count'],
                input_data['female_count'],
                occupation_code,
                input_data['travel_days'],
                month_code,
                type_code
            ]], columns=['同行人数', '男生人数', '女生人数', '职业_编码', '旅游天数', '旅游月份_编码', '出行类型_编码'])

            # 预测
            prediction = self.model.predict(features)[0]
            return round(prediction, 2)

        except Exception as e:
            logger.error(f"预测失败: {str(e)}")
            raise


class HistoryManager:
    """历史记录管理器"""

    def __init__(self):
        self.history_file = CONFIG['HISTORY_FILE']

    def load_history(self):
        """加载历史记录"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"加载历史记录失败: {str(e)}")
        return []

    def save_history(self, history):
        """保存历史记录"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存历史记录失败: {str(e)}")

    def add_record(self, input_data, prediction):
        """添加新记录"""
        history = self.load_history()
        record = {
            'id': len(history) + 1,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'input': input_data,
            'prediction': prediction
        }
        history.append(record)

        # 只保留最近100条记录
        if len(history) > 100:
            history = history[-100:]

        self.save_history(history)
        return history


class DataVisualizer:
    """数据可视化类"""

    def __init__(self):
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
        plt.rcParams['axes.unicode_minus'] = False
        self.colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FECA57', '#FF9FF3']

    @lru_cache(maxsize=1)
    def load_data(self):
        """加载数据并缓存"""
        return pd.read_csv(CONFIG['DATA_FILE'])

    def generate_plots(self):
        """生成所有图表"""
        df = self.load_data()

        return {
            'occupation': self._plot_occupation(df),
            'monthly': self._plot_monthly(df),
            'distribution': self._plot_distribution(df),
            'travel_type': self._plot_travel_type(df)
        }

    def _plot_to_base64(self, fig):
        """将图表转换为base64"""
        buf = BytesIO()
        fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close(fig)
        return base64.b64encode(buf.getvalue()).decode('utf-8')

    def _plot_occupation(self, df):
        """职业消费图表"""
        fig, ax = plt.subplots(figsize=(8, 5))
        occupation_consume = df.groupby('职业')['总消费额(元)'].mean().sort_values(ascending=False)
        bars = ax.bar(occupation_consume.index, occupation_consume.values,
                      color=self.colors, alpha=0.8)

        ax.set_title('不同职业游客平均消费额', fontsize=12, fontweight='bold', pad=10)
        ax.set_xlabel('职业', fontsize=10)
        ax.set_ylabel('平均消费额（元）', fontsize=10)
        ax.tick_params(axis='x', rotation=45, labelsize=9)
        ax.tick_params(axis='y', labelsize=9)

        # 在柱子上显示数值
        for bar, v in zip(bars, occupation_consume.values):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2., height + 10,
                    f'{v:.0f}', ha='center', va='bottom', fontsize=8)

        plt.tight_layout()
        return self._plot_to_base64(fig)

    def _plot_monthly(self, df):
        """月度消费趋势"""
        fig, ax = plt.subplots(figsize=(8, 4))
        month_consume = df.groupby('旅游月份')['总消费额(元)'].sum()
        ax.plot(month_consume.index, month_consume.values, marker='o', linewidth=2,
                color='#FF6B6B', markersize=4, alpha=0.8)

        ax.set_title('月度消费趋势', fontsize=12, fontweight='bold', pad=10)
        ax.set_xlabel('月份', fontsize=10)
        ax.set_ylabel('总消费额(元)', fontsize=10)
        ax.set_xticks(range(1, 13))
        ax.tick_params(labelsize=9)
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        return self._plot_to_base64(fig)

    def _plot_distribution(self, df):
        """消费分布"""
        fig, ax = plt.subplots(figsize=(8, 4))
        consume_data = df['总消费额(元)']
        n, bins, patches = ax.hist(consume_data, bins=20, color='#4ECDC4',
                                   alpha=0.7, edgecolor='black', linewidth=0.5)

        ax.set_title('消费金额分布直方图', fontsize=12, fontweight='bold', pad=10)
        ax.set_xlabel('消费金额（元）', fontsize=10)
        ax.set_ylabel('频次', fontsize=10)
        ax.tick_params(labelsize=9)

        # 累计百分比线
        ax2 = ax.twinx()
        cumulative = np.cumsum(n) / np.sum(n) * 100
        ax2.plot(bins[:-1] + (bins[1] - bins[0]) / 2, cumulative,
                 color='#FF6B6B', linewidth=2, marker='o', markersize=2)
        ax2.set_ylabel('累计百分比 (%)', fontsize=10, color='#FF6B6B')
        ax2.tick_params(axis='y', labelcolor='#FF6B6B', labelsize=9)
        ax2.set_ylim(0, 100)

        plt.tight_layout()
        return self._plot_to_base64(fig)

    def _plot_travel_type(self, df):
        """出行类型分析"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

        # 左侧：平均消费
        type_avg = df.groupby('出行类型')['总消费额(元)'].mean()
        ax1.bar(type_avg.index, type_avg.values,
                color=['#FF6B6B', '#4ECDC4', '#45B7D1', '#FECA57'], alpha=0.8)
        ax1.set_title('不同出行类型平均消费', fontsize=11, fontweight='bold')
        ax1.tick_params(axis='x', rotation=45, labelsize=8)
        ax1.tick_params(axis='y', labelsize=8)

        # 右侧：人数分布
        type_count = df['出行类型'].value_counts()
        ax2.pie(type_count.values, labels=type_count.index, autopct='%1.1f%%',
                colors=['#FF6B6B', '#4ECDC4', '#45B7D1', '#FECA57'], startangle=90)
        ax2.set_title('出行类型分布', fontsize=11, fontweight='bold')

        plt.tight_layout()
        return self._plot_to_base64(fig)


# 初始化组件
predictor = ConsumptionPredictor()
history_manager = HistoryManager()
visualizer = DataVisualizer()

# 启动时加载模型
predictor.load_or_train_model()

# HTML模板（优化版本）
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>鸡公山旅游消费预测系统</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <style>
        :root {
            --primary: #667eea;
            --secondary: #764ba2;
            --success: #10b981;
            --danger: #ef4444;
            --warning: #f59e0b;
            --light: #f8fafc;
            --dark: #1e293b;
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
            min-height: 100vh;
            padding: 20px;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            position: relative;
            overflow: hidden;
        }

        .container::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
            background: linear-gradient(90deg, var(--primary), var(--secondary));
        }

        .header {
            text-align: center;
            margin-bottom: 40px;
        }

        .header h1 {
            color: var(--dark);
            margin-bottom: 10px;
            font-size: 2.5rem;
            font-weight: 700;
        }

        .header .subtitle {
            color: #64748b;
            font-size: 1.2rem;
            font-weight: 300;
        }

        .form-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
            padding: 30px;
            background: var(--light);
            border-radius: 15px;
            border: 1px solid #e2e8f0;
        }

        .form-group {
            display: flex;
            flex-direction: column;
        }

        .form-group label {
            margin-bottom: 8px;
            font-weight: 600;
            color: var(--dark);
            font-size: 0.9rem;
        }

        .form-control {
            padding: 12px 16px;
            border: 2px solid #e2e8f0;
            border-radius: 10px;
            font-size: 14px;
            transition: all 0.3s ease;
            background: white;
        }

        .form-control:focus {
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }

        .btn {
            padding: 15px 30px;
            background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            margin-top: 10px;
            transition: all 0.3s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }

        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(102, 126, 234, 0.3);
        }

        .btn:active {
            transform: translateY(0);
        }

        .result {
            margin: 30px 0;
            padding: 30px;
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            border-radius: 15px;
            text-align: center;
            color: white;
            animation: fadeIn 0.5s ease-in;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .prediction {
            font-size: 3rem;
            font-weight: bold;
            margin: 15px 0;
            text-shadow: 0 2px 10px rgba(0,0,0,0.2);
        }

        .tabs {
            display: flex;
            margin: 40px 0 20px;
            border-bottom: 2px solid #e2e8f0;
            gap: 10px;
        }

        .tab {
            padding: 15px 30px;
            background: none;
            border: none;
            cursor: pointer;
            font-size: 14px;
            font-weight: 600;
            color: #64748b;
            border-bottom: 3px solid transparent;
            transition: all 0.3s ease;
            border-radius: 8px 8px 0 0;
        }

        .tab:hover {
            background: #f1f5f9;
            color: var(--dark);
        }

        .tab.active {
            color: var(--primary);
            border-bottom-color: var(--primary);
            background: #f8fafc;
        }

        .tab-content {
            display: none;
            animation: fadeIn 0.3s ease-in;
        }

        .tab-content.active {
            display: block;
        }

        .plots-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 25px;
            margin-top: 20px;
        }

        .plot-card {
            background: white;
            padding: 20px;
            border-radius: 15px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            text-align: center;
            border: 1px solid #e2e8f0;
            transition: transform 0.3s ease;
        }

        .plot-card:hover {
            transform: translateY(-5px);
        }

        .plot-card h3 {
            margin-bottom: 15px;
            color: var(--dark);
            font-size: 1.1rem;
            font-weight: 600;
        }

        .plot-card img {
            max-width: 100%;
            height: auto;
            border-radius: 8px;
        }

        .history-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }

        .history-table th,
        .history-table td {
            padding: 15px;
            text-align: left;
            border-bottom: 1px solid #e2e8f0;
        }

        .history-table th {
            background: #f8fafc;
            font-weight: 600;
            color: var(--dark);
            font-size: 0.9rem;
        }

        .history-table tr:hover {
            background: #f8fafc;
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }

        .stat-card {
            background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
            color: white;
            padding: 25px;
            border-radius: 15px;
            text-align: center;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }

        .stat-value {
            font-size: 2rem;
            font-weight: bold;
            margin: 10px 0;
        }

        .stat-label {
            font-size: 0.9rem;
            opacity: 0.9;
        }

        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }

        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid var(--primary);
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        @media (max-width: 768px) {
            .container { padding: 20px; }
            .header h1 { font-size: 2rem; }
            .form-container { grid-template-columns: 1fr; }
            .plots-grid { grid-template-columns: 1fr; }
            .tabs { flex-wrap: wrap; }
            .tab { flex: 1; min-width: 120px; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1><i class="fas fa-mountain"></i> 鸡公山旅游消费预测系统</h1>
            <p class="subtitle">基于机器学习算法的智能消费预测与数据分析平台</p>
        </div>

        <!-- 预测表单 -->
        <form method="POST" class="form-container" onsubmit="showLoading()">
            <div class="form-group">
                <label for="tourist_count"><i class="fas fa-users"></i> 游客人数</label>
                <input type="number" id="tourist_count" name="tourist_count" class="form-control" min="1" required value="2">
            </div>
            <div class="form-group">
                <label for="male_count"><i class="fas fa-male"></i> 男生人数</label>
                <input type="number" id="male_count" name="male_count" class="form-control" min="0" required value="1">
            </div>
            <div class="form-group">
                <label for="female_count"><i class="fas fa-female"></i> 女生人数</label>
                <input type="number" id="female_count" name="female_count" class="form-control" min="0" required value="1">
            </div>
            <div class="form-group">
                <label for="occupation"><i class="fas fa-briefcase"></i> 职业</label>
                <select id="occupation" name="occupation" class="form-control" required>
                    <option value="学生">学生</option>
                    <option value="企业职员">企业职员</option>
                    <option value="教师">教师</option>
                    <option value="公务员">公务员</option>
                    <option value="自由职业者">自由职业者</option>
                    <option value="退休人员">退休人员</option>
                </select>
            </div>
            <div class="form-group">
                <label for="travel_days"><i class="fas fa-calendar-day"></i> 旅游天数</label>
                <select id="travel_days" name="travel_days" class="form-control" required>
                    <option value="1">1天</option>
                    <option value="2" selected>2天</option>
                    <option value="3">3天</option>
                    <option value="4">4天</option>
                    <option value="5">5天</option>
                </select>
            </div>
            <div class="form-group">
                <label for="travel_month"><i class="fas fa-calendar-alt"></i> 旅游月份</label>
                <select id="travel_month" name="travel_month" class="form-control" required>
                    {% for month in range(1, 13) %}
                    <option value="{{ month }}" {% if month == current_month %}selected{% endif %}>{{ month }}月</option>
                    {% endfor %}
                </select>
            </div>
            <div class="form-group">
                <label for="travel_type"><i class="fas fa-user-friends"></i> 出行类型</label>
                <select id="travel_type" name="travel_type" class="form-control" required>
                    <option value="单人">单人</option>
                    <option value="情侣">情侣</option>
                    <option value="家庭" selected>家庭</option>
                    <option value="朋友">朋友</option>
                </select>
            </div>
            <button type="submit" class="btn">
                <i class="fas fa-crystal-ball"></i> 预测消费金额
            </button>
        </form>

        <div class="loading" id="loading">
            <div class="spinner"></div>
            <p>正在分析数据，请稍候...</p>
        </div>

        <!-- 预测结果 -->
        {% if prediction is not none %}
        <div class="result">
            <h2><i class="fas fa-bullseye"></i> 预测结果</h2>
            <p>预计总消费额：</p>
            <div class="prediction">¥{{ prediction }}</div>
            <p><i class="fas fa-lightbulb"></i> 提示：此金额为基于历史数据的估算值，实际消费可能因个人选择而有所不同</p>
        </div>
        {% endif %}

        <!-- 标签页 -->
        <div class="tabs">
            <button class="tab active" onclick="switchTab('analytics')">
                <i class="fas fa-chart-bar"></i> 数据分析
            </button>
            <button class="tab" onclick="switchTab('history')">
                <i class="fas fa-history"></i> 预测历史
            </button>
            <button class="tab" onclick="switchTab('stats')">
                <i class="fas fa-chart-pie"></i> 数据统计
            </button>
        </div>

        <!-- 数据分析标签页 -->
        <div id="analytics" class="tab-content active">
            <div class="plots-grid">
                <div class="plot-card">
                    <h3><i class="fas fa-chart-bar"></i> 不同职业平均消费额</h3>
                    <img src="data:image/png;base64,{{ plots.occupation }}" alt="职业消费图表" loading="lazy">
                </div>
                <div class="plot-card">
                    <h3><i class="fas fa-chart-line"></i> 月度消费趋势</h3>
                    <img src="data:image/png;base64,{{ plots.monthly }}" alt="月度消费趋势图表" loading="lazy">
                </div>
                <div class="plot-card">
                    <h3><i class="fas fa-chart-area"></i> 消费金额分布</h3>
                    <img src="data:image/png;base64,{{ plots.distribution }}" alt="消费分布图表" loading="lazy">
                </div>
                <div class="plot-card">
                    <h3><i class="fas fa-users"></i> 出行类型分析</h3>
                    <img src="data:image/png;base64,{{ plots.travel_type }}" alt="出行类型图表" loading="lazy">
                </div>
            </div>
        </div>

        <!-- 预测历史标签页 -->
        <div id="history" class="tab-content">
            {% if history %}
            <table class="history-table">
                <thead>
                    <tr>
                        <th><i class="fas fa-clock"></i> 时间</th>
                        <th><i class="fas fa-user-friends"></i> 游客信息</th>
                        <th><i class="fas fa-money-bill-wave"></i> 预测金额</th>
                    </tr>
                </thead>
                <tbody>
                    {% for record in history[-10:]|reverse %}
                    <tr>
                        <td>{{ record.timestamp }}</td>
                        <td>{{ record.input.tourist_count }}人({{ record.input.male_count }}男{{ record.input.female_count }}女) · {{ record.input.occupation }} · {{ record.input.travel_days }}天 · {{ record.input.travel_type }}</td>
                        <td style="font-weight: bold; color: #f5576c;">¥{{ record.prediction }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% else %}
            <div style="text-align: center; color: #666; padding: 40px;">
                <i class="fas fa-inbox" style="font-size: 3rem; margin-bottom: 15px; opacity: 0.5;"></i>
                <p>暂无预测历史记录</p>
            </div>
            {% endif %}
        </div>

        <!-- 数据统计标签页 -->
        <div id="stats" class="tab-content">
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-label">总预测次数</div>
                    <div class="stat-value">{{ history|length }}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">平均预测金额</div>
                    <div class="stat-value">¥{{ avg_prediction }}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">最高预测金额</div>
                    <div class="stat-value">¥{{ max_prediction }}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">最常用出行类型</div>
                    <div class="stat-value">{{ popular_travel_type }}</div>
                </div>
            </div>
        </div>
    </div>

    <script>
        function switchTab(tabName) {
            // 隐藏所有标签内容
            document.querySelectorAll('.tab-content').forEach(tab => {
                tab.classList.remove('active');
            });
            // 移除所有标签的激活状态
            document.querySelectorAll('.tab').forEach(tab => {
                tab.classList.remove('active');
            });
            // 显示选中的标签内容
            document.getElementById(tabName).classList.add('active');
            // 激活选中的标签
            event.currentTarget.classList.add('active');
        }

        function showLoading() {
            document.getElementById('loading').style.display = 'block';
        }

        // 自动计算女生人数
        document.getElementById('tourist_count').addEventListener('input', updateGenderCounts);
        document.getElementById('male_count').addEventListener('input', updateGenderCounts);

        function updateGenderCounts() {
            const touristCount = parseInt(document.getElementById('tourist_count').value) || 0;
            const maleCount = parseInt(document.getElementById('male_count').value) || 0;
            const femaleInput = document.getElementById('female_count');

            if (touristCount >= maleCount) {
                femaleInput.value = touristCount - maleCount;
            } else {
                document.getElementById('male_count').value = touristCount;
                femaleInput.value = 0;
            }
        }

        // 设置当前月份为默认值
        const currentMonth = new Date().getMonth() + 1;
        const monthSelect = document.getElementById('travel_month');
        if (monthSelect) {
            monthSelect.value = currentMonth;
        }

        // 页面加载完成后隐藏加载状态
        document.addEventListener('DOMContentLoaded', function() {
            document.getElementById('loading').style.display = 'none';
        });
    </script>
</body>
</html>
'''


@app.route('/', methods=['GET', 'POST'])
def index():
    """主页面"""
    prediction = None
    plots = visualizer.generate_plots()
    history = history_manager.load_history()

    # 计算统计数据
    if history:
        predictions = [record['prediction'] for record in history]
        avg_prediction = round(sum(predictions) / len(predictions), 2)
        max_prediction = max(predictions)
        travel_types = [record['input']['travel_type'] for record in history]
        popular_travel_type = max(set(travel_types), key=travel_types.count)
    else:
        avg_prediction = max_prediction = 0
        popular_travel_type = "暂无数据"

    if request.method == 'POST':
        try:
            # 获取表单输入
            input_data = {
                'tourist_count': int(request.form['tourist_count']),
                'male_count': int(request.form['male_count']),
                'female_count': int(request.form['female_count']),
                'occupation': request.form['occupation'],
                'travel_days': int(request.form['travel_days']),
                'travel_month': int(request.form['travel_month']),
                'travel_type': request.form['travel_type']
            }

            # 进行预测
            prediction = predictor.predict(input_data)

            # 保存记录
            history_manager.add_record(input_data, prediction)
            history = history_manager.load_history()

            # 更新统计数据
            if history:
                predictions = [record['prediction'] for record in history]
                avg_prediction = round(sum(predictions) / len(predictions), 2)
                max_prediction = max(predictions)
                travel_types = [record['input']['travel_type'] for record in history]
                popular_travel_type = max(set(travel_types), key=travel_types.count)

            logger.info(f"预测完成: {prediction}元")

        except Exception as e:
            logger.error(f"预测处理失败: {str(e)}")
            # 这里可以添加错误提示

    current_month = datetime.now().month

    return render_template_string(
        HTML_TEMPLATE,
        prediction=prediction,
        plots=plots,
        history=history,
        avg_prediction=avg_prediction,
        max_prediction=max_prediction,
        popular_travel_type=popular_travel_type,
        current_month=current_month,
        range=range
    )


@app.route('/api/history')
def get_history():
    """API接口：获取历史数据"""
    history = history_manager.load_history()
    return jsonify(history)


@app.route('/health')
def health_check():
    """健康检查接口"""
    return jsonify({
        'status': 'healthy',
        'model_loaded': predictor.is_trained,
        'timestamp': datetime.now().isoformat()
    })


if __name__ == '__main__':
    logger.info(f"启动消费预测系统，端口: {CONFIG['PORT']}")
    app.run(debug=False, host='0.0.0.0', port=CONFIG['PORT'])
