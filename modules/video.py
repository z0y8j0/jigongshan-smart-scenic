from pathlib import Path
from flask import Flask, render_template_string
ROOT = Path(__file__).resolve().parents[1]
app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))
VIDEO_DATA = [
    {
        "filename": "video1.mp4",
        "title": "云海风光",
        "desc": "记录山顶云海翻涌的瞬间",
        "detail": "拍摄于海拔2000米的南方观景台，当日气温15℃，云层厚度约500米，拍摄设备为手机稳定器+广角镜头。",
        "tags": ["自然风景", "户外拍摄", "云海"]
    },
    {
        "filename": "video2.mp4",
        "title": "冬日美景",
        "desc": "城市灯光与车流交织",
        "detail": "拍摄于冬季夜晚的城市主干道，时长30秒，采用慢门拍摄手法，展现车流形成的光轨效果。",
        "tags": ["城市夜景", "慢门摄影", "冬日"]
    },
    {
        "filename": "video3.mp4",
        "title": "森林溪流",
        "desc": "林间溪流的自然白噪音",
        "detail": "拍摄于原始森林腹地，溪流流速约0.5m/s，录制了纯自然环境音，适合放松冥想。",
        "tags": ["自然风景", "声音素材", "森林"]
    }
]

VIDEO_DATA = [item for item in VIDEO_DATA if (ROOT / "static/videos" / item["filename"]).is_file()]

RED_STORIES = [
    {
        "title": "鸡公山会议旧址",
        "content": "1927年，中共河南省委在鸡公山召开紧急会议，传达八七会议精神，部署秋收起义，成为豫南革命的重要转折点。",
        "image": "story1.jpg"  # 需在 static/images/ 下放置该图片
    },
    {
        "title": "红军游击队根据地",
        "content": "土地革命时期，鸡公山周边成为红军游击队的重要活动区域，队员们依靠山地优势开展游击战，多次粉碎敌人围剿。",
        "image": "story2.jpg"
    },
    {
        "title": "抗日战地医院",
        "content": "抗日战争时期，鸡公山因地势隐蔽，被改建为战地医院，救治了大量抗日将士，见证了军民鱼水情。",
        "image": "story3.jpg"
    }
]


@app.route('/')
def video_with_red_stories():
    html_content = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>鸡公山宣传视频 + 红色事迹展示</title>
        <style>
            /* 全局重置与基础样式 */
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
                font-family: "Microsoft Yahei", "Helvetica Neue", Arial, sans-serif;
            }
            body {
                background-color: #f0f2f5;
                color: #333;
                line-height: 1.7;
                padding: 20px 0;
            }
            .page-container {
                width: 90%;
                max-width: 1200px;
                margin: 0 auto;
                padding: 30px;
                background-color: #fff;
                border-radius: 12px;
                box-shadow: 0 8px 30px rgba(0, 0, 0, 0.05);
            }
            h1, h2 {
                color: #1a237e;
                margin-bottom: 24px;
                font-weight: 700;
                border-bottom: 3px solid #3949ab;
                padding-bottom: 12px;
                position: relative;
            }
            h1::after, h2::after {
                content: '';
                position: absolute;
                bottom: -3px;
                left: 0;
                width: 80px;
                height: 3px;
                background-color: #5c6bc0;
            }
            /* 新增：红色事迹标题特殊样式（红色主题） */
            .red-section h2 {
                color: #d32f2f;
                border-bottom-color: #f44336;
            }
            .red-section h2::after {
                background-color: #ff7979;
            }

            /* 标签栏样式（不变） */
            .tag-bar {
                margin: 30px 0 40px;
                display: flex;
                flex-wrap: wrap;
                gap: 12px;
            }
            .filter-tag {
                background: #e8eaf6;
                color: #3949ab;
                padding: 10px 20px;
                border-radius: 30px;
                cursor: pointer;
                transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
                font-size: 14px;
                font-weight: 500;
                white-space: nowrap;
                box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
            }
            .filter-tag:hover {
                background: #d1d9ff;
                transform: translateY(-2px);
                box-shadow: 0 4px 8px rgba(57, 73, 171, 0.15);
            }
            .filter-tag.active {
                background: #3949ab;
                color: white;
                box-shadow: 0 4px 12px rgba(57, 73, 171, 0.25);
                transform: translateY(-2px);
            }

            /* 视频项样式（不变） */
            .video-list {
                display: flex;
                flex-direction: column;
                gap: 30px;
                margin-bottom: 60px; /* 新增：与下方红色事迹拉开距离 */
            }
            .video-item {
                display: flex;
                gap: 24px;
                background-color: #fff;
                border-radius: 12px;
                overflow: hidden;
                transition: transform 0.4s ease, box-shadow 0.4s ease;
                border: 1px solid #f5f5f5;
                opacity: 0;
                transform: translateY(20px);
                animation: fadeInUp 0.6s ease forwards;
            }
            .video-item:nth-child(1) { animation-delay: 0.1s; }
            .video-item:nth-child(2) { animation-delay: 0.2s; }
            .video-item:nth-child(3) { animation-delay: 0.3s; }
            .video-item:hover {
                transform: translateY(-8px);
                box-shadow: 0 15px 30px rgba(0, 0, 0, 0.08);
                border-color: transparent;
            }
            .video-player {
                width: 55%;
                min-width: 300px;
                aspect-ratio: 16 / 9;
                background-color: #000;
            }
            video {
                width: 100%;
                height: 100%;
                object-fit: cover;
                border-radius: 12px 0 0 12px;
                display: block;
            }
            .text-side {
                width: 45%;
                padding: 30px;
                display: flex;
                flex-direction: column;
                justify-content: center;
            }
            .text-side h3 {
                color: #1a237e;
                margin-bottom: 15px;
                font-size: 22px;
                font-weight: 600;
                transition: color 0.3s ease;
            }
            .video-item:hover .text-side h3 { color: #3949ab; }
            .text-side p {
                margin-bottom: 15px;
                color: #555;
                font-size: 15px;
                line-height: 1.8;
            }
            .text-side p strong { color: #3949ab; font-weight: 600; }
            .tag-group {
                margin: 20px 0;
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
            }
            .item-tag {
                background: #f0f2ff;
                color: #3949ab;
                padding: 6px 12px;
                border-radius: 6px;
                font-size: 13px;
                cursor: pointer;
                transition: all 0.2s ease;
                font-weight: 500;
            }
            .item-tag:hover {
                background: #3949ab;
                color: white;
                transform: translateY(-2px);
            }
            .detail {
                color: #666;
                font-size: 14px;
                line-height: 1.8;
                margin-top: auto;
                padding-top: 15px;
                border-top: 1px dashed #eee;
            }

            /* 新增：红色事迹样式 */
            .red-stories-list {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 25px;
            }
            .red-story-item {
                background-color: #fff;
                border-radius: 12px;
                overflow: hidden;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
                transition: transform 0.3s ease, box-shadow 0.3s ease;
                border: 1px solid #fef0f0;
            }
            .red-story-item:hover {
                transform: translateY(-5px);
                box-shadow: 0 8px 20px rgba(211, 47, 47, 0.1);
                border-color: #fccccc;
            }
            .story-image {
                width: 100%;
                height: 200px;
                object-fit: cover;
                display: block;
            }
            .story-content {
                padding: 20px;
            }
            .story-content h3 {
                color: #d32f2f;
                margin-bottom: 10px;
                font-size: 18px;
                font-weight: 600;
            }
            .story-content p {
                color: #666;
                font-size: 14px;
                line-height: 1.7;
            }

            /* 动画定义（不变） */
            @keyframes fadeInUp {
                from { opacity: 0; transform: translateY(20px); }
                to { opacity: 1; transform: translateY(0); }
            }

            /* 响应式布局适配 */
            @media (max-width: 992px) {
                .video-item { flex-direction: column; }
                .video-player, .text-side { width: 100%; }
                video { border-radius: 12px 12px 0 0; }
            }
            @media (max-width: 576px) {
                body { padding: 10px 0; }
                .page-container { width: 95%; padding: 20px 15px; }
                .filter-tag { padding: 8px 15px; font-size: 13px; }
                .red-stories-list { grid-template-columns: 1fr; } /* 移动端红色事迹单列显示 */
            }
        </style>
    </head>
    <body>
        <div class="page-container">
            <!-- 第一部分：视频展示（不变） -->
            <h1>鸡公山宣传视频展示</h1>
            <div class="tag-bar">
                <span class="filter-tag active" data-tag="all">全部视频</span>
                {% set all_tags = [] %}
                {% for video in video_data %}
                    {% for tag in video.tags %}
                        {% if tag not in all_tags %}
                            {% set _ = all_tags.append(tag) %}
                            <span class="filter-tag" data-tag="{{ tag }}">{{ tag }}</span>
                        {% endif %}
                    {% endfor %}
                {% endfor %}
            </div>
            <div class="video-list">
                {% for video in video_data %}
                    <div class="video-item" data-tags="{{ video.tags|join(',') }}">
                        <div class="video-player">
                            <video controls preload="metadata">
                                <source src="{{ url_for('static', filename='videos/' + video.filename) }}" type="video/mp4">
                                你的浏览器不支持视频播放
                            </video>
                        </div>
                        <div class="text-side">
                            <h3>{{ video.title }}</h3>
                            <p><strong>简介：</strong>{{ video.desc }}</p>
                            <div class="tag-group">
                                <strong>分类：</strong>
                                {% for tag in video.tags %}
                                    <span class="item-tag" data-tag="{{ tag }}">{{ tag }}</span>
                                {% endfor %}
                            </div>
                            <p class="detail"><strong>详细信息：</strong>{{ video.detail }}</p>
                        </div>
                    </div>
                {% endfor %}
            </div>

            <!-- 第二部分：鸡公山红色事迹（新增） -->
            <div class="red-section">
                <h2>鸡公山红色事迹</h2>
                <div class="red-stories-list">
                    {% for story in red_stories %}
                        <div class="red-story-item">
                            <!-- 红色事迹图片 -->
                            <img src="{{ url_for('static', filename='images/' + story.image) }}"
                                 alt="{{ story.title }}" class="story-image">
                            <!-- 红色事迹内容 -->
                            <div class="story-content">
                                <h3>{{ story.title }}</h3>
                                <p>{{ story.content }}</p>
                            </div>
                        </div>
                    {% endfor %}
                </div>
            </div>
        </div>

        <script>
            // 视频筛选逻辑（不变）
            const filterTags = document.querySelectorAll('.filter-tag, .item-tag');
            const videoItems = document.querySelectorAll('.video-item');

            filterTags.forEach(tag => {
                tag.addEventListener('click', () => {
                    const targetTag = tag.getAttribute('data-tag');
                    document.querySelectorAll('.filter-tag').forEach(t => t.classList.remove('active'));
                    document.querySelector(`.filter-tag[data-tag="${targetTag}"]`).classList.add('active');

                    videoItems.forEach(item => {
                        const itemTags = item.getAttribute('data-tags').split(',');
                        if (targetTag === 'all' || itemTags.includes(targetTag)) {
                            item.style.display = 'flex';
                            item.offsetHeight;
                            item.style.opacity = '0';
                            item.style.transform = 'translateY(20px)';
                            setTimeout(() => {
                                item.style.opacity = '1';
                                item.style.transform = 'translateY(0)';
                            }, 50);
                            if (window.innerWidth < 992) item.style.flexDirection = 'column';
                        } else {
                            item.style.opacity = '0';
                            item.style.transform = 'translateY(20px)';
                            setTimeout(() => item.style.display = 'none', 300);
                        }
                    });
                });
            });

            // 窗口 resize 逻辑（不变）
            window.addEventListener('resize', () => {
                const activeTag = document.querySelector('.filter-tag.active').getAttribute('data-tag');
                videoItems.forEach(item => {
                    if (item.style.display === 'flex' || item.style.display === '') {
                        item.style.flexDirection = window.innerWidth < 992 ? 'column' : 'row';
                    }
                });
            });
        </script>
    </body>
    </html>
    '''
    return render_template_string(html_content, video_data=VIDEO_DATA, red_stories=RED_STORIES)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5102)
