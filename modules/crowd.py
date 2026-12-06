from pathlib import Path
from flask import Flask, render_template, jsonify, request, send_file
from datetime import datetime, timedelta
import pandas as pd
from io import BytesIO
import random
import threading
import time
import json

ROOT = Path(__file__).resolve().parents[1]
app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))

# 鸡公山景区景点数据 - 基于实际距离信息优化
scenic_spots = {
    "报晓峰": {"capacity": 800, "popularity": 9, "location": [32.130, 114.065], "type": "自然景观",
               "elevation": "主峰"},
    "美龄舞厅": {"capacity": 200, "popularity": 7, "location": [32.128, 114.063], "type": "历史建筑",
                 "elevation": "半山腰"},
    "中正防空洞": {"capacity": 150, "popularity": 6, "location": [32.1282, 114.0635], "type": "历史遗迹",
                   "elevation": "美龄舞厅下方"},
    "逍夏园": {"capacity": 300, "popularity": 5, "location": [32.127, 114.062], "type": "休闲园林",
               "elevation": "半山腰"},
    "颐庐": {"capacity": 250, "popularity": 8, "location": [32.126, 114.061], "type": "历史建筑",
             "elevation": "半山腰"},
    "万国广场": {"capacity": 1000, "popularity": 6, "location": [32.125, 114.060], "type": "广场",
                 "elevation": "核心区"},
    "姊妹楼": {"capacity": 180, "popularity": 5, "location": [32.124, 114.059], "type": "历史建筑",
               "elevation": "南街附近"},
    "月湖": {"capacity": 600, "popularity": 7, "location": [32.123, 114.058], "type": "自然景观", "elevation": "山脚"},
    "星湖": {"capacity": 500, "popularity": 6, "location": [32.122, 114.057], "type": "自然景观", "elevation": "山脚"},
    "鸡公山博物馆": {"capacity": 400, "popularity": 7, "location": [32.129, 114.064], "type": "文化设施",
                     "elevation": "核心区"},
    "马歇尔楼": {"capacity": 200, "popularity": 4, "location": [32.1275, 114.0625], "type": "历史建筑",
                 "elevation": "半山腰"},
    "美国大楼": {"capacity": 250, "popularity": 5, "location": [32.1265, 114.0615], "type": "历史建筑",
                 "elevation": "半山腰"}
}

# 基于实际距离的步行时间矩阵（分钟）
walking_time_matrix = {
    "报晓峰": {
        "美龄舞厅": 18, "中正防空洞": 20, "逍夏园": 25, "颐庐": 30,
        "万国广场": 35, "姊妹楼": 40, "月湖": 45, "星湖": 50,
        "鸡公山博物馆": 15, "马歇尔楼": 22, "美国大楼": 28
    },
    "美龄舞厅": {
        "报晓峰": 18, "中正防空洞": 4, "逍夏园": 10, "颐庐": 12,
        "万国广场": 15, "姊妹楼": 18, "月湖": 22, "星湖": 25,
        "鸡公山博物馆": 8, "马歇尔楼": 6, "美国大楼": 10
    },
    "中正防空洞": {
        "报晓峰": 20, "美龄舞厅": 4, "逍夏园": 8, "颐庐": 10,
        "万国广场": 12, "姊妹楼": 15, "月湖": 18, "星湖": 20,
        "鸡公山博物馆": 10, "马歇尔楼": 8, "美国大楼": 12
    },
    "逍夏园": {
        "报晓峰": 25, "美龄舞厅": 10, "中正防空洞": 8, "颐庐": 5,
        "万国广场": 8, "姊妹楼": 12, "月湖": 15, "星湖": 18,
        "鸡公山博物馆": 12, "马歇尔楼": 6, "美国大楼": 8
    },
    "颐庐": {
        "报晓峰": 30, "美龄舞厅": 12, "中正防空洞": 10, "逍夏园": 5,
        "万国广场": 8, "姊妹楼": 10, "月湖": 12, "星湖": 15,
        "鸡公山博物馆": 15, "马歇尔楼": 8, "美国大楼": 6
    },
    "万国广场": {
        "报晓峰": 35, "美龄舞厅": 15, "中正防空洞": 12, "逍夏园": 8,
        "颐庐": 8, "姊妹楼": 8, "月湖": 10, "星湖": 12,
        "鸡公山博物馆": 18, "马歇尔楼": 10, "美国大楼": 8
    },
    "姊妹楼": {
        "报晓峰": 40, "美龄舞厅": 18, "中正防空洞": 15, "逍夏园": 12,
        "颐庐": 10, "万国广场": 8, "月湖": 10, "星湖": 12,
        "鸡公山博物馆": 20, "马歇尔楼": 12, "美国大楼": 10
    },
    "月湖": {
        "报晓峰": 45, "美龄舞厅": 22, "中正防空洞": 18, "逍夏园": 15,
        "颐庐": 12, "万国广场": 10, "姊妹楼": 10, "星湖": 5,
        "鸡公山博物馆": 25, "马歇尔楼": 15, "美国大楼": 12
    },
    "星湖": {
        "报晓峰": 50, "美龄舞厅": 25, "中正防空洞": 20, "逍夏园": 18,
        "颐庐": 15, "万国广场": 12, "姊妹楼": 12, "月湖": 5,
        "鸡公山博物馆": 28, "马歇尔楼": 18, "美国大楼": 15
    },
    "鸡公山博物馆": {
        "报晓峰": 15, "美龄舞厅": 8, "中正防空洞": 10, "逍夏园": 12,
        "颐庐": 15, "万国广场": 18, "姊妹楼": 20, "月湖": 25,
        "星湖": 28, "马歇尔楼": 10, "美国大楼": 12
    },
    "马歇尔楼": {
        "报晓峰": 22, "美龄舞厅": 6, "中正防空洞": 8, "逍夏园": 6,
        "颐庐": 8, "万国广场": 10, "姊妹楼": 12, "月湖": 15,
        "星湖": 18, "鸡公山博物馆": 10, "美国大楼": 5
    },
    "美国大楼": {
        "报晓峰": 28, "美龄舞厅": 10, "中正防空洞": 12, "逍夏园": 8,
        "颐庐": 6, "万国广场": 8, "姊妹楼": 10, "月湖": 12,
        "星湖": 15, "鸡公山博物馆": 12, "马歇尔楼": 5
    }
}

# 观光电瓶车路线
sightseeing_routes = {
    "A线": ["报晓峰", "美龄舞厅", "中正防空洞", "鸡公山博物馆"],
    "B线": ["万国广场", "颐庐", "逍夏园", "姊妹楼"],
    "C线": ["月湖", "星湖", "万国广场", "美龄舞厅"]
}

# 电瓶车间隔时间（分钟）
sightseeing_interval = 15

# 实时客流数据
real_time_data = {}
user_locations = {}


def init_real_time_data():
    """初始化实时数据"""
    current_hour = datetime.now().hour
    for spot_name, spot_info in scenic_spots.items():
        base_factor = 0.3
        if (9 <= current_hour <= 11) or (14 <= current_hour <= 16):
            base_factor = 0.7

        popularity_factor = spot_info["popularity"] / 10
        current_people = int(spot_info["capacity"] * base_factor * popularity_factor * random.uniform(0.8, 1.2))

        real_time_data[spot_name] = {
            "current_people": current_people,
            "capacity_rate": round((current_people / spot_info["capacity"]) * 100, 1),
            "waiting_time": calculate_waiting_time(current_people, spot_info["capacity"]),
            "status": get_congestion_status(current_people, spot_info["capacity"]),
            "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "elevation": spot_info["elevation"]
        }


def calculate_waiting_time(current_people, capacity):
    """计算等待时间"""
    congestion_level = current_people / capacity
    if congestion_level < 0.3:
        return random.randint(0, 5)
    elif congestion_level < 0.6:
        return random.randint(5, 15)
    elif congestion_level < 0.8:
        return random.randint(15, 30)
    else:
        return random.randint(30, 60)


def get_congestion_status(current_people, capacity):
    """获取拥堵状态"""
    rate = current_people / capacity
    if rate < 0.3:
        return "畅通"
    elif rate < 0.6:
        return "适中"
    elif rate < 0.8:
        return "拥挤"
    else:
        return "严重拥挤"


def update_real_time_data():
    """更新实时数据"""
    while True:
        try:
            current_hour = datetime.now().hour
            for spot_name, spot_info in scenic_spots.items():
                current_data = real_time_data.get(spot_name, {})
                current_people = current_data.get("current_people", 0)

                # 更合理的客流变化逻辑
                if current_people == 0:
                    # 初始化客流
                    base_factor = 0.3
                    if (9 <= current_hour <= 11) or (14 <= current_hour <= 16):
                        base_factor = 0.7
                    popularity_factor = spot_info["popularity"] / 10
                    new_people = int(spot_info["capacity"] * base_factor * popularity_factor * random.uniform(0.8, 1.2))
                else:
                    # 基于时间段的客流变化
                    change_range = 0.1
                    if (9 <= current_hour <= 11):
                        change_range = 0.15  # 上午高峰
                    elif (14 <= current_hour <= 16):
                        change_range = 0.12  # 下午高峰
                    elif (17 <= current_hour <= 19):
                        change_range = -0.1  # 傍晚减少

                    change_factor = random.uniform(-change_range, change_range)
                    new_people = int(current_people * (1 + change_factor))

                new_people = max(10, min(new_people, spot_info["capacity"]))

                real_time_data[spot_name] = {
                    "current_people": new_people,
                    "capacity_rate": round((new_people / spot_info["capacity"]) * 100, 1),
                    "waiting_time": calculate_waiting_time(new_people, spot_info["capacity"]),
                    "status": get_congestion_status(new_people, spot_info["capacity"]),
                    "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "elevation": spot_info["elevation"]
                }

            time.sleep(10)  # 每10秒更新一次
        except Exception as e:
            print(f"更新实时数据时出错: {e}")
            time.sleep(10)


def get_walking_time(from_spot, to_spot):
    """获取准确的步行时间"""
    if from_spot == to_spot:
        return 0
    return walking_time_matrix.get(from_spot, {}).get(to_spot, 20)  # 默认20分钟


def get_sightseeing_time(from_spot, to_spot):
    """获取观光电瓶车时间"""
    base_time = get_walking_time(from_spot, to_spot) * 0.3  # 电瓶车比步行快70%
    return max(5, int(base_time))  # 最少5分钟


def recommend_route(current_location, preferences=None):
    """推荐路线"""
    if preferences is None:
        preferences = {}

    # 基于实际距离的智能推荐
    all_spots = list(scenic_spots.keys())
    if current_location in all_spots:
        all_spots.remove(current_location)

    # 计算综合评分（距离 + 热度 - 拥堵）
    spot_scores = []
    for spot in all_spots:
        walking_time = get_walking_time(current_location, spot)
        spot_data = real_time_data.get(spot, {})
        congestion_penalty = spot_data.get("capacity_rate", 0) / 10
        popularity = scenic_spots[spot]["popularity"]

        score = popularity * 2 - walking_time - congestion_penalty
        spot_scores.append((spot, score, walking_time))

    # 按评分排序
    spot_scores.sort(key=lambda x: x[1], reverse=True)

    recommended_route = []
    for spot, score, walking_time in spot_scores[:6]:
        spot_data = real_time_data.get(spot, {})
        if spot_data.get("status") != "严重拥挤":
            recommended_route.append({
                "name": spot,
                "walking_time": walking_time,
                "sightseeing_time": get_sightseeing_time(current_location, spot),
                "waiting_time": spot_data.get("waiting_time", 0),
                "status": spot_data.get("status", "未知"),
                "elevation": scenic_spots[spot]["elevation"],
                "score": round(score, 2)
            })

    return recommended_route


def find_optimal_route(start_spot, target_spots, max_time=240):
    """寻找最优路线（旅行商问题简化版）"""
    from itertools import permutations

    if not target_spots:
        return [], 0

    if len(target_spots) == 1:
        return target_spots, get_walking_time(start_spot, target_spots[0])

    # 生成所有可能的路线排列
    best_route = None
    best_time = float('inf')

    for permutation in permutations(target_spots):
        total_time = get_walking_time(start_spot, permutation[0])
        feasible = True

        for i in range(len(permutation) - 1):
            segment_time = get_walking_time(permutation[i], permutation[i + 1])
            total_time += segment_time

            if total_time > max_time:
                feasible = False
                break

        if feasible and total_time < best_time:
            best_time = total_time
            best_route = permutation

    return list(best_route) if best_route else target_spots, best_time


def get_route_tips(from_spot, to_spot):
    """根据具体路线提供提示"""
    tips = []

    # 基于实际距离的特殊提示
    if from_spot == "美龄舞厅" and to_spot == "中正防空洞":
        tips.append("两个景点位置相近，防空洞在美龄舞厅下方，步行仅需3-5分钟")
    elif from_spot == "颐庐" and to_spot == "美龄舞厅":
        tips.append("距离约1.23千米，建议步行欣赏沿途风景")
    elif from_spot == "姊妹楼" and to_spot == "美龄舞厅":
        tips.append("距离约1.02千米，可从南街步行前往")
    elif from_spot == "报晓峰" and to_spot in ["美龄舞厅", "颐庐"]:
        tips.append("报晓峰与此景点南北对峙，视野开阔")

    # 拥堵提示
    from_data = real_time_data.get(from_spot, {})
    to_data = real_time_data.get(to_spot, {})

    if from_data.get("status") in ["拥挤", "严重拥挤"]:
        tips.append(f"{from_spot}当前{from_data.get('status')}")
    if to_data.get("status") in ["拥挤", "严重拥挤"]:
        tips.append(f"{to_spot}当前{to_data.get('status')}")

    if not tips:
        tips.append("路线畅通，祝您游玩愉快！")

    return tips


# Flask路由
@app.route('/')
def index():
    """首页"""
    return render_template('index1.html', spots=scenic_spots)


@app.route('/api/health')
def health_check():
    """健康检查接口"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "spots_count": len(scenic_spots),
        "active_users": len(user_locations),
        "system_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


@app.route('/api/current-location', methods=['POST'])
def set_current_location():
    """设置当前位置"""
    try:
        data = request.json
        user_id = data.get('user_id', 'default_user')
        location_name = data.get('location')

        if location_name in scenic_spots:
            user_locations[user_id] = scenic_spots[location_name]["location"]
            return jsonify({
                "status": "success",
                "message": f"位置已更新为 {location_name}",
                "location": location_name
            })
        else:
            return jsonify({"status": "error", "message": "未知位置"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"设置位置时出错: {str(e)}"})


@app.route('/api/real-time-data')
def get_real_time_data():
    """获取实时数据"""
    try:
        return jsonify({
            "data": real_time_data,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_spots": len(real_time_data)
        })
    except Exception as e:
        return jsonify({"error": f"获取实时数据时出错: {str(e)}"})


@app.route('/api/recommend-route')
def get_recommended_route():
    """获取推荐路线"""
    try:
        user_id = request.args.get('user_id', 'default_user')

        if user_id not in user_locations:
            return jsonify({"error": "请先设置当前位置"})

        # 获取用户当前位置
        current_location = None
        for spot_name, spot_info in scenic_spots.items():
            if spot_info["location"] == user_locations[user_id]:
                current_location = spot_name
                break

        if not current_location:
            return jsonify({"error": "无法确定当前位置"})

        route = recommend_route(current_location)
        return jsonify({
            "current_location": current_location,
            "recommended_route": route,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    except Exception as e:
        return jsonify({"error": f"获取推荐路线时出错: {str(e)}"})


@app.route('/api/navigation/<from_spot>/<to_spot>')
def get_navigation(from_spot, to_spot):
    """获取导航信息"""
    try:
        if from_spot not in scenic_spots or to_spot not in scenic_spots:
            return jsonify({"error": "景点不存在"})

        walking_time = get_walking_time(from_spot, to_spot)
        sightseeing_time = get_sightseeing_time(from_spot, to_spot)

        # 检查是否有观光电瓶车
        has_sightseeing = False
        sightseeing_route = None
        for route_name, stops in sightseeing_routes.items():
            if from_spot in stops and to_spot in stops:
                has_sightseeing = True
                sightseeing_route = route_name
                break

        navigation_info = {
            "from": from_spot,
            "to": to_spot,
            "walking_time": walking_time,
            "walking_time_display": f"{walking_time}分钟",
            "sightseeing_time": sightseeing_time,
            "sightseeing_time_display": f"{sightseeing_time}分钟" if has_sightseeing else "无直达电瓶车",
            "has_sightseeing": has_sightseeing,
            "sightseeing_route": sightseeing_route,
            "elevation_change": f"{scenic_spots[from_spot]['elevation']} → {scenic_spots[to_spot]['elevation']}",
            "route_tips": get_route_tips(from_spot, to_spot),
            "distance_estimate": f"约{walking_time * 80}米"  # 估算距离
        }

        return jsonify(navigation_info)
    except Exception as e:
        return jsonify({"error": f"获取导航信息时出错: {str(e)}"})


@app.route('/api/sightseeing-routes')
def get_sightseeing_routes():
    """获取观光电瓶车路线信息"""
    try:
        routes_info = {}
        for route_name, stops in sightseeing_routes.items():
            total_time = 0
            route_stops = []

            # 计算每段路程时间
            for i in range(len(stops) - 1):
                segment_time = get_sightseeing_time(stops[i], stops[i + 1])
                total_time += segment_time
                route_stops.append({
                    "from": stops[i],
                    "to": stops[i + 1],
                    "time": segment_time
                })

            routes_info[route_name] = {
                "stops": stops,
                "route_details": route_stops,
                "total_time": total_time,
                "total_time_display": f"{total_time}分钟",
                "interval": sightseeing_interval,
                "interval_display": f"{sightseeing_interval}分钟一班",
                "next_vehicle": random.randint(1, sightseeing_interval),
                "next_vehicle_display": f"{random.randint(1, sightseeing_interval)}分钟后到达"
            }

        return jsonify(routes_info)
    except Exception as e:
        return jsonify({"error": f"获取电瓶车路线时出错: {str(e)}"})


@app.route('/api/optimal-route')
def get_optimal_route():
    """获取包含多个目标点的最优路线"""
    try:
        user_id = request.args.get('user_id', 'default_user')
        target_spots = request.args.getlist('spots')

        if user_id not in user_locations:
            return jsonify({"error": "请先设置当前位置"})

        # 获取用户当前位置
        current_location = None
        for spot_name, spot_info in scenic_spots.items():
            if spot_info["location"] == user_locations[user_id]:
                current_location = spot_name
                break

        if not current_location:
            return jsonify({"error": "无法确定当前位置"})

        if not target_spots:
            return jsonify({"error": "请选择目标景点"})

        # 验证目标景点
        valid_spots = [spot for spot in target_spots if spot in scenic_spots]
        if not valid_spots:
            return jsonify({"error": "没有有效的目标景点"})

        optimal_route, total_time = find_optimal_route(current_location, valid_spots)

        route_details = []
        prev_spot = current_location
        for spot in optimal_route:
            walking_time = get_walking_time(prev_spot, spot)
            route_details.append({
                "from": prev_spot,
                "to": spot,
                "walking_time": walking_time,
                "walking_time_display": f"{walking_time}分钟",
                "elevation": scenic_spots[spot]["elevation"]
            })
            prev_spot = spot

        total_with_visit = total_time + len(optimal_route) * 15  # 每个景点游览15分钟

        return jsonify({
            "start": current_location,
            "optimal_route": optimal_route,
            "total_walking_time": total_time,
            "total_walking_time_display": f"{total_time}分钟",
            "route_details": route_details,
            "estimated_completion": f"约{total_with_visit}分钟（含游览）",
            "total_spots": len(optimal_route),
            "efficiency": f"{(len(optimal_route) / total_time * 60) if total_time > 0 else 0:.1f}景点/小时"
        })
    except Exception as e:
        return jsonify({"error": f"获取最优路线时出错: {str(e)}"})


@app.route('/api/emergency-info')
def get_emergency_info():
    """获取应急信息"""
    try:
        evacuation_scenarios = {
            "踩踏风险": {
                "affected_areas": ["报晓峰", "万国广场"],
                "response": "启动单向通行，开放应急通道",
                "estimated_time": "15分钟",
                "level": "高风险"
            },
            "恶劣天气": {
                "affected_areas": ["报晓峰", "美龄舞厅", "逍夏园"],
                "response": "开放室内场所，提供雨具租赁",
                "estimated_time": "立即执行",
                "level": "中风险"
            },
            "设备故障": {
                "affected_areas": ["观光电瓶车站点"],
                "response": "启动备用车辆，安排接驳服务",
                "estimated_time": "10分钟",
                "level": "低风险"
            }
        }

        emergency_supplies = {
            "报晓峰服务站": {"supplies": ["保温毯", "饮用水", "急救包", "充电宝"], "status": "充足",
                             "location": "主峰观景台旁"},
            "美龄舞厅": {"supplies": ["雨衣", "热水", "简单药品", "口罩"], "status": "充足", "location": "舞厅入口处"},
            "万国广场服务站": {"supplies": ["所有应急物资", "充电宝", "轮椅", "儿童推车"], "status": "充足",
                               "location": "广场中心"},
            "游客中心": {"supplies": ["地图", "导游服务", "失物招领", "投诉受理"], "status": "正常",
                         "location": "景区入口"}
        }

        return jsonify({
            "evacuation_scenarios": evacuation_scenarios,
            "emergency_supplies": emergency_supplies,
            "emergency_contact": "0376-8888888",
            "medical_contact": "0376-9999999",
            "security_contact": "0376-7777777",
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    except Exception as e:
        return jsonify({"error": f"获取应急信息时出错: {str(e)}"})


@app.route('/api/export-data')
def export_data():
    """导出数据到Excel"""
    try:
        spot_data = []
        for spot_name, spot_info in scenic_spots.items():
            real_time = real_time_data.get(spot_name, {})
            spot_data.append({
                "景点名称": spot_name,
                "类型": spot_info["type"],
                "海拔位置": spot_info["elevation"],
                "承载量": spot_info["capacity"],
                "实时人数": real_time.get("current_people", 0),
                "占用率": f"{real_time.get('capacity_rate', 0)}%",
                "等待时间": f"{real_time.get('waiting_time', 0)}分钟",
                "状态": real_time.get("status", "未知"),
                "最后更新": real_time.get("last_update", "")
            })

        df = pd.DataFrame(spot_data)

        # 添加步行时间矩阵
        time_matrix_data = []
        for from_spot in scenic_spots.keys():
            for to_spot in scenic_spots.keys():
                if from_spot != to_spot:
                    time_matrix_data.append({
                        "起点": from_spot,
                        "终点": to_spot,
                        "步行时间(分钟)": get_walking_time(from_spot, to_spot),
                        "电瓶车时间(分钟)": get_sightseeing_time(from_spot, to_spot)
                    })

        time_df = pd.DataFrame(time_matrix_data)

        # 添加观光电瓶车信息
        sightseeing_data = []
        for route_name, stops in sightseeing_routes.items():
            total_time = 0
            for i in range(len(stops) - 1):
                total_time += get_sightseeing_time(stops[i], stops[i + 1])

            sightseeing_data.append({
                "路线名称": route_name,
                "站点序列": " → ".join(stops),
                "总运行时间": f"{total_time}分钟",
                "发车间隔": f"{sightseeing_interval}分钟"
            })
        sightseeing_df = pd.DataFrame(sightseeing_data)

        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name="实时客流数据", index=False)
            time_df.to_excel(writer, sheet_name="景点间通行时间", index=False)
            sightseeing_df.to_excel(writer, sheet_name="观光电瓶车", index=False)

            # 添加统计信息
            summary_data = {
                "统计项目": ["总景点数", "平均占用率", "拥挤景点数", "畅通景点数", "数据更新时间"],
                "数值": [
                    len(scenic_spots),
                    f"{sum(real_time_data.get(spot, {}).get('capacity_rate', 0) for spot in scenic_spots) / len(scenic_spots):.1f}%",
                    sum(1 for spot in scenic_spots if
                        real_time_data.get(spot, {}).get('status') in ['拥挤', '严重拥挤']),
                    sum(1 for spot in scenic_spots if real_time_data.get(spot, {}).get('status') == '畅通'),
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name="数据统计", index=False)

        output.seek(0)
        return send_file(
            output,
            as_attachment=True,
            download_name=f"鸡公山智能导览数据_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        return jsonify({"error": f"导出数据时出错: {str(e)}"})


@app.route('/api/spots-info')
def get_spots_info():
    """获取所有景点基本信息"""
    try:
        spots_info = {}
        for spot_name, spot_info in scenic_spots.items():
            real_time = real_time_data.get(spot_name, {})
            spots_info[spot_name] = {
                "capacity": spot_info["capacity"],
                "popularity": spot_info["popularity"],
                "location": spot_info["location"],
                "type": spot_info["type"],
                "elevation": spot_info["elevation"],
                "current_people": real_time.get("current_people", 0),
                "capacity_rate": real_time.get("capacity_rate", 0),
                "status": real_time.get("status", "未知"),
                "waiting_time": real_time.get("waiting_time", 0)
            }

        return jsonify({
            "spots": spots_info,
            "total_count": len(spots_info),
            "categories": list(set(spot["type"] for spot in scenic_spots.values()))
        })
    except Exception as e:
        return jsonify({"error": f"获取景点信息时出错: {str(e)}"})


# 初始化
init_real_time_data()
# 启动后台更新线程
update_thread = threading.Thread(target=update_real_time_data, daemon=True)
update_thread.start()

if __name__ == '__main__':
    print("鸡公山景区人流量预测系统启动中...")
    print(f"服务地址: http://localhost:5101")
    print(f"API文档: http://localhost:5101/api/health")
    app.run(debug=True, host='0.0.0.0', port=5101)
