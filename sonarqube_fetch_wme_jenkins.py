#!/usr/bin/env python3
"""
SonarQube Issues Fetcher for WME Jenkins Project
从 SonarQube 项目中获取所有 C++ Issues 并保存到 JSON 文件
"""

import requests
import json
import sys
from typing import List, Dict, Any


class SonarQubeIssuesFetcher:
    def __init__(self, base_url: str, project_key: str, token: str = None):
        """
        初始化 SonarQube Issues Fetcher
        
        Args:
            base_url: SonarQube 服务器地址，例如 'https://engci-sonar-sjc.cisco.com/sonar'
            project_key: 项目 Key，例如 'cisco-app.wme-jenkins'
            token: 认证 Token (必需)
        """
        self.base_url = base_url.rstrip('/')
        self.project_key = project_key
        self.session = requests.Session()
        
        # 设置认证 - SonarQube 使用 token 作为用户名，密码为空
        if token:
            self.session.auth = (token, '')
        
        self.api_url = f"{self.base_url}/api/issues/search"
    
    def fetch_all_issues(self, language: str = 'cpp') -> List[Dict[str, Any]]:
        """
        获取指定语言的所有 Issues
        
        Args:
            language: 编程语言，默认 'cpp' (C++)
            
        Returns:
            所有 Issues 的列表
        """
        all_issues = []
        page = 1
        page_size = 500  # SonarQube API 最大支持 500
        
        print(f"开始获取项目 '{self.project_key}' 的 {language.upper()} Issues...")
        
        while True:
            params = {
                'componentKeys': self.project_key,
                'languages': language,
                'ps': page_size,
                'p': page,
                'resolved': 'false'  # 只获取未解决的 Issues，如需所有 Issues 可删除此行
            }
            
            try:
                print(f"正在获取第 {page} 页...")
                response = self.session.get(self.api_url, params=params, verify=True)
                response.raise_for_status()
                
                data = response.json()
                issues = data.get('issues', [])
                
                if not issues:
                    print("没有更多 Issues")
                    break
                
                all_issues.extend(issues)
                total = data.get('total', 0)
                print(f"已获取 {len(all_issues)} / {total} 个 Issues")
                
                # 检查是否还有更多页
                if len(all_issues) >= total:
                    break
                
                page += 1
                
            except requests.exceptions.RequestException as e:
                print(f"错误: 请求失败 - {e}", file=sys.stderr)
                if hasattr(e.response, 'text'):
                    print(f"响应内容: {e.response.text[:200]}", file=sys.stderr)
                break
        
        return all_issues
    
    def save_to_json(self, issues: List[Dict[str, Any]], output_file: str = 'sonarqube_cpp_issues.json'):
        """
        保存 Issues 到 JSON 文件
        
        Args:
            issues: Issues 列表
            output_file: 输出文件名
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'project': self.project_key,
                    'language': 'cpp',
                    'total_issues': len(issues),
                    'issues': issues
                }, f, indent=2, ensure_ascii=False)
            
            print(f"\n✓ 成功保存 {len(issues)} 个 Issues 到 '{output_file}'")
            
        except IOError as e:
            print(f"错误: 无法保存文件 - {e}", file=sys.stderr)
    
    def get_statistics(self, issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取 Issues 统计信息
        
        Args:
            issues: Issues 列表
            
        Returns:
            统计信息字典
        """
        stats = {
            'total': len(issues),
            'by_severity': {},
            'by_type': {},
            'by_status': {}
        }
        
        for issue in issues:
            # 按严重程度统计
            severity = issue.get('severity', 'UNKNOWN')
            stats['by_severity'][severity] = stats['by_severity'].get(severity, 0) + 1
            
            # 按类型统计
            issue_type = issue.get('type', 'UNKNOWN')
            stats['by_type'][issue_type] = stats['by_type'].get(issue_type, 0) + 1
            
            # 按状态统计
            status = issue.get('status', 'UNKNOWN')
            stats['by_status'][status] = stats['by_status'].get(status, 0) + 1
        
        return stats
    
    def print_statistics(self, stats: Dict[str, Any]):
        """
        打印统计信息
        
        Args:
            stats: 统计信息字典
        """
        print("\n" + "="*70)
        print(" 统计信息")
        print("="*70)
        print(f"总计: {stats['total']} 个 Issues")
        
        print(f"\n按严重程度 (Severity):")
        severity_order = ['BLOCKER', 'CRITICAL', 'MAJOR', 'MINOR', 'INFO']
        for severity in severity_order:
            if severity in stats['by_severity']:
                count = stats['by_severity'][severity]
                print(f"  {severity:12} : {count:5} 个")
        
        print(f"\n按类型 (Type):")
        for issue_type, count in sorted(stats['by_type'].items()):
            print(f"  {issue_type:12} : {count:5} 个")
        
        print(f"\n按状态 (Status):")
        for status, count in sorted(stats['by_status'].items()):
            print(f"  {status:12} : {count:5} 个")
        
        print("="*70)


def main():
    # 配置参数
    SONAR_URL = 'https://engci-sonar-sjc.cisco.com/sonar'
    PROJECT_KEY = 'cisco-app.wme-jenkins'
    AUTH_TOKEN = 'c12a5a1813625042131ba9468ef8e99377adc9d8'
    
    # 输出文件名
    OUTPUT_FILE = 'wme_jenkins_cpp_issues.json'
    
    print("="*70)
    print(f" SonarQube C++ Issues Fetcher")
    print("="*70)
    print(f"服务器: {SONAR_URL}")
    print(f"项目: {PROJECT_KEY}")
    print(f"语言: C++")
    print(f"输出文件: {OUTPUT_FILE}")
    print("="*70 + "\n")
    
    # 创建 Fetcher 实例
    fetcher = SonarQubeIssuesFetcher(SONAR_URL, PROJECT_KEY, AUTH_TOKEN)
    
    # 获取所有 C++ Issues
    issues = fetcher.fetch_all_issues(language='cpp')
    
    if not issues:
        print("\n未找到任何 C++ Issues")
        return
    
    # 获取统计信息
    stats = fetcher.get_statistics(issues)
    
    # 打印统计信息
    fetcher.print_statistics(stats)
    
    # 保存到 JSON 文件
    fetcher.save_to_json(issues, OUTPUT_FILE)
    
    print(f"\n任务完成！")


if __name__ == '__main__':
    main()
