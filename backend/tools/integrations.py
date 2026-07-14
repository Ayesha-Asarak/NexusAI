"""External tool integrations."""

import httpx

from core.config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class SlackIntegration:
    def __init__(self) -> None:
        self.token = settings.slack_bot_token

    async def send_message(self, channel: str, text: str) -> bool:
        if not self.token:
            logger.warning("slack_not_configured")
            return False
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {self.token}"},
                json={"channel": channel, "text": text},
            )
            return response.json().get("ok", False)


class JiraIntegration:
    def __init__(self) -> None:
        self.url = settings.jira_url
        self.email = settings.jira_email
        self.token = settings.jira_api_token

    async def create_issue(self, project: str, summary: str, description: str) -> dict | None:
        if not all([self.url, self.email, self.token]):
            logger.warning("jira_not_configured")
            return None
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.url}/rest/api/3/issue",
                auth=(self.email, self.token),
                json={
                    "fields": {
                        "project": {"key": project},
                        "summary": summary,
                        "description": {"type": "doc", "version": 1, "content": [
                            {"type": "paragraph", "content": [{"type": "text", "text": description}]}
                        ]},
                        "issuetype": {"name": "Task"},
                    }
                },
            )
            return response.json() if response.status_code == 201 else None


class GitHubIntegration:
    def __init__(self) -> None:
        self.token = settings.github_token

    async def create_issue(self, owner: str, repo: str, title: str, body: str) -> dict | None:
        if not self.token:
            return None
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"https://api.github.com/repos/{owner}/{repo}/issues",
                headers={"Authorization": f"token {self.token}"},
                json={"title": title, "body": body},
            )
            return response.json() if response.status_code == 201 else None


class NotionIntegration:
    def __init__(self) -> None:
        self.api_key = settings.notion_api_key

    async def create_page(self, database_id: str, properties: dict) -> dict | None:
        if not self.api_key:
            return None
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.notion.com/v1/pages",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Notion-Version": "2022-06-28",
                },
                json={"parent": {"database_id": database_id}, "properties": properties},
            )
            return response.json() if response.status_code == 200 else None
