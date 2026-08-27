import os
from pathlib import Path

from dotenv import load_dotenv
from volcenginesdkarkruntime import Ark

# 从项目根目录加载 .env（API Key）
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

client = Ark(
    # 从 .env 中读取 ARK_API_KEY，请先将其替换为您自己的 Key
    api_key=os.getenv("ARK_API_KEY", ""),
)

print("----- multimodal embeddings request -----")
resp = client.multimodal_embeddings.create(
    model="doubao-embedding-vision-251215",
    input=[
        {
            "type":"text",
            "text":"天很蓝，海很深"
        },
        {
            "type": "image_url",
            "image_url": {
                "url": "https://ark-project.tos-cn-beijing.volces.com/images/view.jpeg"
            }
        }
    ]
)
print(resp)
