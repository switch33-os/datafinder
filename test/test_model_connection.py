"""
DeepSeek / OpenAI 模型连接诊断脚本
用法：venv/Scripts/python test/test_model_connection.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.db import init_db, get_connection

init_db()

# 1. 列出所有已配置的模型
with get_connection() as conn:
    rows = conn.execute("SELECT id, name, model_id, api_base, api_key, is_default, status FROM model_engines").fetchall()

if not rows:
    print("[FAIL] 数据库中没有配置任何模型引擎")
    print("  请先在后台管理 -> 模型引擎 -> 接入模型")
    sys.exit(1)

print(f"已配置 {len(rows)} 个模型引擎:\n")
for r in rows:
    d = dict(r)
    api_key_masked = d['api_key'][:8] + '...' if d['api_key'] else '(空)'
    print(f"  [{d['id']}] {d['name']}")
    print(f"      模型ID:   {d['model_id']}")
    print(f"      API地址:  {d['api_base']}")
    print(f"      API Key:  {api_key_masked}")
    print(f"      默认:     {'[是]' if d['is_default'] else '[否]'}")
    print(f"      状态:     {'[启用]' if d['status'] else '[禁用]'}")
    print()

# 2. 选择默认模型进行测试
default = [r for r in rows if r['is_default']]
test_id = default[0]['id'] if default else rows[0]['id']

print(f"-> 选择模型 ID={test_id} 进行连接测试")
print()

# 3. 测试 OpenAI 连接
from app.models.model_engine import ModelEngineRepository
engine = ModelEngineRepository.get_by_id(test_id)

if not engine:
    print(f"[FAIL] 模型 ID={test_id} 不存在")
    sys.exit(1)

print(f"正在连接 {engine['api_base']} ...")
print(f"模型: {engine['model_id']}")
print()

try:
    client = ModelEngineRepository.get_client(test_id)
    # 尝试简单的流式调用
    stream = client.chat.completions.create(
        model=engine['model_id'],
        messages=[{"role": "user", "content": "你好，请用一句话回复"}],
        temperature=0.7,
        max_tokens=50,
        stream=True
    )
    print(f"[OK] 连接成功！正在接收响应...\n")
    full_text = ""
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            content = chunk.choices[0].delta.content
            full_text += content
    print(f"[OK] 完整响应:")
    print(f"  {full_text}")
    print()
    print("[PASS] DeepSeek / 模型引擎连接测试通过！")
    print("  如果前台仍然无响应，请检查:")
    print("  1. 刷新前台页面（浏览器缓存）")
    print("  2. 检查浏览器控制台是否有报错（F12 -> Console）")
    print("  3. 确认 _xsrf cookie 是否存在")

except Exception as e:
    print(f"[FAIL] 连接失败: {e}")
    print()
    err_str = str(e).lower()
    if "401" in err_str or "unauthorized" in err_str or "auth" in err_str:
        print("  [KEY] 可能原因: API Key 不正确或已过期")
        print("     请检查: API Key 是否以 sk- 开头?")
    elif "404" in err_str or "not found" in err_str:
        print("  [URL] 可能原因: API Base URL 格式不对或模型 ID 不对")
        print("     DeepSeek 请用:")
        print("       API Base: https://api.deepseek.com/v1")
        print("       Model ID: deepseek-chat")
    elif "connect" in err_str or "timeout" in err_str or "time out" in err_str:
        print("  [NET] 可能原因: 网络连接不通")
        print("     请检查服务器是否能访问 api.deepseek.com")
    elif "ssl" in err_str or "certificate" in err_str:
        print("  [SSL] 可能原因: SSL 证书问题")
    else:
        print(f"  请根据错误信息排查")
