from PIL import Image

image_path = r"C:\Users\ko-yoshimura\.gemini\antigravity\brain\2931e643-d991-4e6f-b40d-a6bcc0a4d0d4\app_icon_1772117064269.png"
ico_path = r"c:\Users\ko-yoshimura\Desktop\AntiGravity\pdftopptx\app_icon.ico"
img = Image.open(image_path)
icon_sizes = [(16,16), (32, 32), (48, 48), (64,64), (128, 128), (256, 256)]
img.save(ico_path, format='ICO', sizes=icon_sizes)
print("Icon created successfully at", ico_path)
