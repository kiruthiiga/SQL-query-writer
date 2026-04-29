import google.generativeai as genai
import os

genai.configure(api_key="AIzaSyCVFRdrv6wzE45Q6mbs2LEZKONfsMd2-eU")

for m in genai.list_models():
    print(m.name)