import sys
import os

# Tambahkan current path agar bisa import models
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models.chatbot_service import tanya_chatbot

print("Menguji chatbot...")
response = tanya_chatbot("halo, saya ingin bertanya tentang sarapan oatmeal")
print("Response dari chatbot:")
print(response)
