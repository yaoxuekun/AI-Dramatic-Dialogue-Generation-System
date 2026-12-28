"""漫剧相关 API 接口测试。

测试漫剧 CRUD、大纲生成/修改、分卷/小节等接口。
需要 Java 后端运行在 localhost:8085。
"""
import time

import pytest


@pytest.fixture
def story_session_id(api_client, auth_headers):
    response = api_client.post("/api/chat/start", headers=auth_headers, json={})
    assert response.status_code == 200, response.text
    return response.json()["data"]["id"]


def wait_for_outline(api_client, auth_headers, story_id):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        response = api_client.get(f"/api/story/{story_id}", headers=auth_headers)
        assert response.status_code == 200, response.text
        story = response.json()["data"]
        if story["status"] != "generating":
            assert story["status"] == "volume_pending", story
            return
        time.sleep(0.25)
    pytest.fail("剧情大纲未在测试时限内完成，请检查 AI Worker")


class TestStoryList:
    """GET /api/story/list 漫剧列表接口测试。"""

    def test_list_stories(self, api_client, auth_headers):
        response = api_client.get("/api/story/list", headers=auth_headers, params={
            "page": 1, "size": 10,
        })
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "records" in data["data"]

    def test_list_stories_no_token(self, api_client):
        response = api_client.get("/api/story/list")
        assert response.status_code == 401

    def test_list_stories_pagination(self, api_client, auth_headers):
        response = api_client.get("/api/story/list", headers=auth_headers, params={
            "page": 1, "size": 5,
        })
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["size"] == 5


class TestStoryGenerate:
    """POST /api/story/generate 生成剧情大纲接口测试。"""

    def test_generate_story(self, api_client, auth_headers, story_session_id):
        """生成剧情大纲（异步任务）。"""
        response = api_client.post("/api/story/generate", headers=auth_headers, json={
            "session_id": story_session_id,
            "genre": "科幻",
            "style": "国漫电影感",
            "plot": "一个少年在末日世界中寻找希望",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert "id" in data["data"]

    def test_generate_story_missing_genre(self, api_client, auth_headers, story_session_id):
        """缺少题材应返回校验错误。"""
        response = api_client.post("/api/story/generate", headers=auth_headers, json={
            "session_id": story_session_id,
            "style": "国漫",
        })
        assert response.status_code == 422

    def test_generate_story_no_token(self, api_client):
        response = api_client.post("/api/story/generate", json={
            "genre": "科幻", "style": "国漫",
        })
        assert response.status_code == 401


class TestStoryDetail:
    """GET /api/story/{id} 漫剧详情接口测试。"""

    def test_get_story_detail(self, api_client, auth_headers, story_session_id):
        """获取已生成漫剧的详情。"""
        # 先生成一个漫剧
        gen_resp = api_client.post("/api/story/generate", headers=auth_headers, json={
            "session_id": story_session_id,
            "genre": "奇幻", "style": "日系赛璐璐",
        })
        assert gen_resp.status_code == 200, gen_resp.text
        story_id = gen_resp.json()["data"]["id"]

        response = api_client.get(f"/api/story/{story_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        assert data["data"]["id"] == story_id

    def test_get_nonexistent_story(self, api_client, auth_headers):
        response = api_client.get("/api/story/999999", headers=auth_headers)
        data = response.json()
        assert data["code"] != 200


class TestStoryUpdate:
    """PUT /api/story/{id} 更新漫剧接口测试。"""

    def test_update_story(self, api_client, auth_headers, story_session_id):
        gen_resp = api_client.post("/api/story/generate", headers=auth_headers, json={
            "session_id": story_session_id,
            "genre": "悬疑", "style": "黑白悬疑漫画",
        })
        assert gen_resp.status_code == 200, gen_resp.text
        story_id = gen_resp.json()["data"]["id"]
        wait_for_outline(api_client, auth_headers, story_id)

        response = api_client.put(f"/api/story/{story_id}", headers=auth_headers, json={
            "title": "新标题",
            "genre": "科幻",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200


class TestStoryDelete:
    """DELETE /api/story/{id} 删除漫剧接口测试。"""

    def test_delete_story(self, api_client, auth_headers, story_session_id):
        gen_resp = api_client.post("/api/story/generate", headers=auth_headers, json={
            "session_id": story_session_id,
            "genre": "热血", "style": "复古港漫",
        })
        assert gen_resp.status_code == 200, gen_resp.text
        story_id = gen_resp.json()["data"]["id"]

        response = api_client.delete(f"/api/story/{story_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200

        # 验证已删除
        get_resp = api_client.get(f"/api/story/{story_id}", headers=auth_headers)
        assert get_resp.json()["code"] != 200

    def test_delete_nonexistent_story(self, api_client, auth_headers):
        response = api_client.delete("/api/story/999999", headers=auth_headers)
        data = response.json()
        assert data["code"] != 200


class TestStoryDetailUpdate:
    """PUT /api/story/{id}/detail 手动保存大纲和角色测试。"""

    def test_update_story_detail(self, api_client, auth_headers, story_session_id):
        gen_resp = api_client.post("/api/story/generate", headers=auth_headers, json={
            "session_id": story_session_id,
            "genre": "都市", "style": "水彩治愈系",
        })
        assert gen_resp.status_code == 200, gen_resp.text
        story_id = gen_resp.json()["data"]["id"]
        wait_for_outline(api_client, auth_headers, story_id)

        response = api_client.put(f"/api/story/{story_id}/detail", headers=auth_headers, json={
            "synopsis": "更新后的摘要",
            "full_content": "更新后的大纲内容",
            "characters": [
                {"name": "林澈", "appearance": {"服装": "风衣"}},
                {"name": "周遥", "appearance": "红色围巾"},
            ],
        })
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 200
        characters = data["data"]["characters"]
        assert characters[0]["appearance"] == {"服装": "风衣"}
        assert characters[1]["appearance"] == {"description": "红色围巾"}
