import json
import tornado.websocket
from app.controllers.base import BaseHandler

class WebSocketHandler(BaseHandler, tornado.websocket.WebSocketHandler):
    def open(self):
        if not self.current_user:
            self.close()
            return
        print(f"WebSocket opened for user: {self.current_user}")
    
    def on_message(self, message):
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type == "ping":
                self.write_message({"type": "pong"})
            elif message_type == "chat":
                content = data.get("content", "")
                self.handle_chat_message(content)
            elif message_type == "weather":
                self.handle_weather_query()
            elif message_type == "news":
                self.handle_news_query()
            elif message_type == "music":
                self.handle_music_query()
            elif message_type == "movie":
                self.handle_movie_query()
            elif message_type == "agent":
                self.handle_agent_query(data)
        except json.JSONDecodeError:
            pass
    
    def handle_chat_message(self, content):
        response = {
            "type": "chat",
            "content": f"收到消息: {content}",
            "user_id": self.get_current_user_id()
        }
        self.write_message(response)
    
    def handle_weather_query(self):
        response = {
            "type": "weather",
            "content": "天气查询功能开发中..."
        }
        self.write_message(response)
    
    def handle_news_query(self):
        response = {
            "type": "news",
            "content": "新闻查询功能开发中..."
        }
        self.write_message(response)
    
    def handle_music_query(self):
        response = {
            "type": "music",
            "content": "音乐推荐功能开发中..."
        }
        self.write_message(response)
    
    def handle_movie_query(self):
        response = {
            "type": "movie",
            "content": "电影推荐功能开发中..."
        }
        self.write_message(response)
    
    def handle_agent_query(self, data):
        agent_type = data.get("agent_type", "")
        content = data.get("content", "")
        response = {
            "type": "agent",
            "agent_type": agent_type,
            "content": f"数字员工[{agent_type}]收到消息: {content}"
        }
        self.write_message(response)
    
    def on_close(self):
        print(f"WebSocket closed for user: {self.current_user}")
    
    def check_origin(self, origin):
        return True
    
    def get_current_user_id(self):
        return 1