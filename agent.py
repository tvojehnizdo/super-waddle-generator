#!/usr/bin/env python3
"""
 Super Waddle AI Agent
Generuje React komponenty, dokumentaci a marketing content
"""

import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from dotenv import load_dotenv
from openai import OpenAI
from github import Github, GithubException

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv()

class SuperWaddleAgent:
    """AI Agent pro generování Super Waddle komponent"""
    
    def __init__(self):
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key or "YOUR_KEY" in api_key:
                raise ValueError(" OPENAI_API_KEY not set! Edit .env")
            
            github_token = os.getenv("GITHUB_TOKEN")
            if not github_token or "YOUR_TOKEN" in github_token:
                raise ValueError(" GITHUB_TOKEN not set! Edit .env")
            
            self.openai_client = OpenAI(api_key=api_key)
            self.github_client = Github(github_token)
            
            repo_name = os.getenv("GITHUB_REPO_NAME")
            self.repo = self.github_client.get_user().get_repo(repo_name)
            
            self.task_log: List[Dict] = []
            self.today = datetime.now().strftime("%Y-%m-%d")
            
            logger.info(" Agent initialized")
            logger.info(f"   Repository: {self.repo.full_name}")
            
        except Exception as e:
            logger.error(f" Init failed: {str(e)}")
            raise
    
    def generate_component(self, component_name: str, description: str) -> Optional[str]:
        logger.info(f" Generating: {component_name}")
        
        prompt = f"""
You are an expert React developer. Generate a professional React component.

Component Name: {component_name}
Description: {description}

Requirements:
- Use Super Waddle components (Button, Card, Header from 'superwaddle')
- TypeScript (.tsx)
- Responsive design
- Production-ready
- Include comments

Write ONLY code. No explanations.
"""
        
        try:
            response = self.openai_client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4"),
                messages=[
                    {"role": "system", "content": "You are a React expert. Return only clean code."},
                    {"role": "user", "content": prompt}
                ],
                temperature=float(os.getenv("OPENAI_TEMPERATURE", 0.7)),
                max_tokens=2500
            )
            
            component_code = response.choices[0].message.content
            
            self.task_log.append({
                "task": "generate_component",
                "name": component_name,
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "tokens": response.usage.total_tokens
            })
            
            logger.info(f" {component_name} generated")
            return component_code
            
        except Exception as e:
            logger.error(f" Error: {str(e)}")
            self.task_log.append({
                "task": "generate_component",
                "name": component_name,
                "status": "failed",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return None
    
    def push_to_github(self, file_path: str, content: str, message: str) -> Optional[str]:
        logger.info(f" Pushing: {file_path}")
        
        try:
            branch_name = f"feature/{file_path.replace('/', '-').replace('.tsx', '')}"
            timestamp = datetime.now().strftime('%H%M%S')
            branch_name = f"{branch_name}-{timestamp}"
            
            main_branch = self.repo.get_branch("main")
            
            self.repo.create_git_ref(
                ref=f"refs/heads/{branch_name}",
                sha=main_branch.commit.sha
            )
            logger.info(f"   Branch: {branch_name}")
            
            self.repo.create_file(
                path=file_path,
                message=message,
                content=content,
                branch=branch_name
            )
            logger.info(f"   File: {file_path}")
            
            pr = self.repo.create_pull(
                title=message,
                body=f" AI Generated\nFile: {file_path}\nGenerated: {datetime.now().isoformat()}",
                head=branch_name,
                base="main"
            )
            
            pr_url = pr.html_url
            logger.info(f"   PR: {pr_url}")
            
            self.task_log.append({
                "task": "push_to_github",
                "file": file_path,
                "pr_url": pr_url,
                "status": "success",
                "timestamp": datetime.now().isoformat()
            })
            
            return pr_url
            
        except Exception as e:
            logger.error(f" Push error: {str(e)}")
            self.task_log.append({
                "task": "push_to_github",
                "file": file_path,
                "status": "failed",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
            return None
    
    def generate_marketing_posts(self, count: int = 5) -> List[str]:
        logger.info(f" Generating {count} marketing posts")
        
        prompt = f"""
Generate {count} unique Twitter/X posts for a React e-commerce template.

Requirements:
- Max 280 characters each
- Include #ReactJS #WebDev
- Include emoji
- Professional but friendly

Format: JSON array
"""
        
        try:
            response = self.openai_client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8,
                max_tokens=1500
            )
            
            posts_text = response.choices[0].message.content
            
            try:
                posts = json.loads(posts_text)
            except:
                posts = [p.strip() for p in posts_text.split('\n') if p.strip() and len(p) > 10]
            
            self.task_log.append({
                "task": "generate_marketing",
                "posts_count": len(posts),
                "status": "success",
                "timestamp": datetime.now().isoformat()
            })
            
            logger.info(f" Generated {len(posts)} posts")
            return posts[:count]
            
        except Exception as e:
            logger.error(f" Marketing error: {str(e)}")
            return []
    
    def generate_daily_report(self) -> Dict:
        logger.info(" Generating report")
        
        completed = len([t for t in self.task_log if t["status"] == "success"])
        failed = len([t for t in self.task_log if t["status"] == "failed"])
        
        report = {
            "date": self.today,
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "tasks_completed": completed,
                "tasks_failed": failed,
                "total_tasks": len(self.task_log)
            },
            "tasks": self.task_log,
            "status": "success" if failed == 0 else "partial"
        }
        
        logger.info(f" Report: {completed} success, {failed} failed")
        return report
    
    def run(self) -> Dict:
        logger.info("=" * 70)
        logger.info(" STARTING AI AGENT WORKFLOW")
        logger.info("=" * 70)
        
        components = [
            ("ProductCard", "Komponenta pro zobrazení produktu"),
            ("ShoppingCart", "Komponenta pro nákupní košík"),
            ("Checkout", "Stránka pro nákupní proces"),
            ("AppHeader", "Hlavička aplikace"),
        ]
        
        for i, (name, desc) in enumerate(components, 1):
            logger.info(f"\n[{i}/{len(components)}] {name}...")
            code = self.generate_component(name, desc)
            
            if code:
                self.push_to_github(
                    f"src/components/{name}.tsx",
                    code,
                    f" AI: Generate {name}"
                )
        
        logger.info(f"\n[{len(components)+1}/{len(components)+2}] Marketing...")
        posts = self.generate_marketing_posts(5)
        
        if posts:
            posts_md = "\n\n".join([f"**POST {i+1}:**\n{post}" for i, post in enumerate(posts)])
            self.push_to_github(
                "MARKETING_POSTS.md",
                f"# Marketing Posts\n\n{posts_md}",
                " AI: Marketing posts"
            )
        
        logger.info(f"\n[{len(components)+2}/{len(components)+2}] Report...")
        report = self.generate_daily_report()
        
        Path("reports").mkdir(exist_ok=True)
        with open(f"reports/report-{self.today}.json", "w") as f:
            json.dump(report, f, indent=2)
        
        logger.info("\n" + "=" * 70)
        logger.info(" AGENT WORKFLOW COMPLETED")
        logger.info("=" * 70)
        
        return report


def main():
    try:
        agent = SuperWaddleAgent()
        report = agent.run()
        
        print("\n" + "=" * 70)
        print(" FINAL REPORT")
        print("=" * 70)
        print(json.dumps(report, indent=2))
        
        logger.info(f"\n All done!")
        logger.info(f" Check PRs: https://github.com/tvojehnizdo/super-waddle-generator/pulls")
        
    except Exception as e:
        logger.error(f" Fatal: {str(e)}")
        raise


if __name__ == "__main__":
    main()
