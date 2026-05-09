"""
GitHub热门项目爬虫
爬取GitHub Trending页面的热门开源项目数据
作者：刘梦畅
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re
from datetime import datetime
import os


class GitHubTrendingCrawler:
    def __init__(self):
        self.base_url = "https://github.com/trending"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'keep-alive',
        }
        self.projects_data = []
        
    def parse_stars(self, stars_text):
        """解析Star数量"""
        try:
            if not stars_text:
                return 0
            
            # 移除逗号和空格
            stars_text = stars_text.replace(',', '').replace(' ', '').strip()
            
            # 处理k（千）
            if 'k' in stars_text.lower():
                number = float(stars_text.lower().replace('k', ''))
                return int(number * 1000)
            
            # 直接是数字
            return int(stars_text)
        except:
            return 0
    
    def classify_popularity(self, stars):
        """根据Star数分类项目热度"""
        if stars < 1000:
            return "新兴项目"
        elif stars < 10000:
            return "热门项目"
        elif stars < 50000:
            return "明星项目"
        else:
            return "顶级项目"
    
    def extract_tech_tags(self, description, language):
        """提取技术标签"""
        tags = []
        
        # 添加主要语言
        if language:
            tags.append(language)
        
        # 常见技术关键词
        tech_keywords = [
            'AI', 'Machine Learning', 'Deep Learning', 'Neural Network',
            'Web', 'API', 'Framework', 'Library', 'Tool',
            'Docker', 'Kubernetes', 'Cloud', 'DevOps',
            'Database', 'Frontend', 'Backend', 'Full Stack',
            'Mobile', 'iOS', 'Android', 'React', 'Vue', 'Angular'
        ]
        
        if description:
            desc_lower = description.lower()
            for keyword in tech_keywords:
                if keyword.lower() in desc_lower:
                    tags.append(keyword)
        
        return ','.join(tags[:5]) if tags else "未分类"
    
    def crawl_trending(self, language="", since="daily"):
        """
        爬取GitHub Trending
        language: 编程语言过滤（如 python, javascript, 空字符串表示所有语言）
        since: 时间范围（daily, weekly, monthly）
        """
        url = self.base_url
        if language:
            url += f"/{language}"
        
        params = {'since': since}
        
        print(f"开始爬取GitHub Trending...")
        print(f"语言: {language if language else '所有语言'}, 时间范围: {since}")
        print("=" * 60)
        
        try:
            # 添加延时
            time.sleep(random.uniform(1, 2))
            
            response = requests.get(url, params=params, headers=self.headers, timeout=15)
            
            if response.status_code != 200:
                print(f"请求失败，状态码: {response.status_code}")
                return False
            
            soup = BeautifulSoup(response.text, 'lxml')
            
            # 查找项目列表
            articles = soup.find_all('article', class_='Box-row')
            
            if not articles:
                print("未找到项目数据，可能页面结构已变化")
                return False
            
            print(f"找到 {len(articles)} 个项目")
            
            for article in articles:
                try:
                    project_info = {}
                    
                    # 项目名称和链接
                    h2 = article.find('h2', class_='h3')
                    if h2:
                        link = h2.find('a')
                        if link:
                            project_name = link.get('href', '').strip('/')
                            project_info['项目名称'] = project_name
                            project_info['项目链接'] = f"https://github.com{link.get('href', '')}"
                        else:
                            continue
                    else:
                        continue
                    
                    # 项目描述
                    desc = article.find('p', class_='col-9')
                    project_info['项目描述'] = desc.text.strip() if desc else "无描述"
                    
                    # 编程语言
                    lang_span = article.find('span', attrs={'itemprop': 'programmingLanguage'})
                    language_name = lang_span.text.strip() if lang_span else "未知"
                    project_info['编程语言'] = language_name
                    
                    # Star数量
                    stars_link = article.find('a', href=re.compile(r'/stargazers'))
                    if stars_link:
                        stars_text = stars_link.text.strip()
                        total_stars = self.parse_stars(stars_text)
                    else:
                        total_stars = 0
                    
                    project_info['Star总数'] = total_stars
                    
                    # 今日Star数
                    today_stars_span = article.find('span', class_='d-inline-block float-sm-right')
                    if today_stars_span:
                        today_text = today_stars_span.text.strip()
                        today_stars = self.parse_stars(today_text.split()[0])
                    else:
                        today_stars = 0
                    
                    project_info['今日Star数'] = today_stars
                    
                    # Fork数量
                    fork_link = article.find('a', href=re.compile(r'/forks'))
                    if fork_link:
                        fork_text = fork_link.text.strip()
                        forks = self.parse_stars(fork_text)
                    else:
                        forks = 0
                    
                    project_info['Fork数'] = forks
                    
                    # 项目热度分类
                    project_info['热度等级'] = self.classify_popularity(total_stars)
                    
                    # 技术标签
                    project_info['技术标签'] = self.extract_tech_tags(
                        project_info['项目描述'], 
                        language_name
                    )
                    
                    # 爬取时间
                    project_info['爬取时间'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    
                    self.projects_data.append(project_info)
                    
                except Exception as e:
                    print(f"解析单个项目时出错: {e}")
                    continue
            
            print(f"成功爬取 {len(self.projects_data)} 个项目")
            return True
            
        except Exception as e:
            print(f"爬取失败: {e}")
            return False
    
    def crawl_multiple_languages(self, languages=['python', 'javascript', 'java', 'go', 'rust'], since="daily"):
        """爬取多个语言的热门项目"""
        print("=" * 80)
        print("GitHub热门项目爬虫 - 多语言爬取")
        print("=" * 80)
        
        for lang in languages:
            print(f"\n正在爬取 {lang.upper()} 项目...")
            self.crawl_trending(language=lang, since=since)
            time.sleep(random.uniform(2, 4))  # 避免请求过快
        
        print("\n" + "=" * 80)
        print(f"爬取完成！共获取 {len(self.projects_data)} 个项目")
    
    def save_to_csv(self, filename='github_trending.csv'):
        """保存为CSV文件"""
        if not self.projects_data:
            print("没有数据可保存")
            return
        
        df = pd.DataFrame(self.projects_data)
        
        # 确保data目录存在
        os.makedirs('data', exist_ok=True)
        filepath = os.path.join('data', filename)
        
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        print(f"\n✓ CSV数据已保存到: {filepath}")
        print(f"  数据行数: {len(df)}")
        print(f"  数据列数: {len(df.columns)}")
        
        # 显示数据预览
        print("\n数据预览:")
        print(df.head(10))
        
        # 显示统计信息
        print("\n数据统计:")
        print(f"  总项目数: {len(df)}")
        print(f"  平均Star数: {df['Star总数'].mean():.0f}")
        print(f"  最高Star数: {df['Star总数'].max()}")
        print(f"  语言分布: {df['编程语言'].value_counts().to_dict()}")
        
        return filepath
    
    def save_to_txt(self, filename='github_trending.txt'):
        """保存为TXT文件"""
        if not self.projects_data:
            print("没有数据可保存")
            return
        
        os.makedirs('data', exist_ok=True)
        filepath = os.path.join('data', filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("GitHub热门项目数据\n")
            f.write(f"爬取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"数据总数: {len(self.projects_data)} 个项目\n")
            f.write("=" * 80 + "\n\n")
            
            for idx, project in enumerate(self.projects_data, 1):
                f.write(f"【项目 {idx}】\n")
                f.write(f"项目名称: {project.get('项目名称', '未知')}\n")
                f.write(f"项目链接: {project.get('项目链接', '未知')}\n")
                f.write(f"项目描述: {project.get('项目描述', '无')}\n")
                f.write(f"编程语言: {project.get('编程语言', '未知')}\n")
                f.write(f"Star总数: {project.get('Star总数', 0):,}\n")
                f.write(f"今日Star: {project.get('今日Star数', 0):,}\n")
                f.write(f"Fork数: {project.get('Fork数', 0):,}\n")
                f.write(f"热度等级: {project.get('热度等级', '未知')}\n")
                f.write(f"技术标签: {project.get('技术标签', '未分类')}\n")
                f.write(f"爬取时间: {project.get('爬取时间', '未知')}\n")
                f.write("-" * 80 + "\n\n")
        
        print(f"✓ TXT数据已保存到: {filepath}")
        return filepath

    def build_summary_payload(self, languages, since):
        """构建推送到n8n的payload (包含所有数据，不排序)"""
        if not self.projects_data:
            return None
        
        # 不再排序和截取，直接返回所有数据
        return {
            'languages': languages,
            'since': since,
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_projects': len(self.projects_data),
            'projects': self.projects_data,
        }

    def send_to_n8n(self, payload, webhook_url):
        """将爬虫结果推送到n8n Webhook"""
        if not payload:
            print("无可推送的数据")
            return False
        if not webhook_url:
            print("未配置 N8N_WEBHOOK_URL，跳过推送")
            return False

        try:
            response = requests.post(webhook_url, json=payload, timeout=30)
            if response.status_code >= 400:
                print(f"推送至 n8n 失败，状态码: {response.status_code}, 响应: {response.text[:200]}")
                return False
            print(f"\n✓ 数据已推送至 n8n: {webhook_url}")
            return True
        except Exception as exc:
            print(f"推送至 n8n 失败: {exc}")
            return False


def main():
    """主函数"""
    print("=" * 80)
    print("GitHub热门项目爬虫")
    print("=" * 80)
    print("\n说明:")
    print("1. 爬取GitHub Trending页面的热门开源项目")
    print("2. 数据包括：项目名、Star数、语言、描述等")
    print("3. 数据来源公开，无反爬限制\n")
    
    # 创建爬虫实例
    crawler = GitHubTrendingCrawler()
    
    # 方式1：爬取所有语言的热门项目
    # crawler.crawl_trending(language="", since="daily")
    
    # 方式2：爬取多个特定语言的项目（推荐）
    languages = ['python', 'javascript', 'java', 'go', 'typescript']
    timeframe = "daily"
    crawler.crawl_multiple_languages(languages, since=timeframe)
    
    # 保存数据
    if crawler.projects_data:
        crawler.save_to_csv('github_trending.csv')
        crawler.save_to_txt('github_trending.txt')

        payload = crawler.build_summary_payload(languages, timeframe)
        # 测试
        crawler.send_to_n8n(payload, "http://localhost:5678/webhook-test/github-trending-summary")
        # 生产
        # crawler.send_to_n8n(payload, "http://localhost:5678/webhook/github-trending-summary")
        
        print("\n" + "=" * 80)
        print("✓ 数据爬取和保存完成！")
        print("=" * 80)
        print("\n下一步：")
        print("1. 运行 analyze_data.py 进行数据分析和可视化")
        print("2. 运行 generate_report.py 生成作业报告")
    else:
        print("\n✗ 未获取到数据，请检查网络连接")


if __name__ == "__main__":
    main()
