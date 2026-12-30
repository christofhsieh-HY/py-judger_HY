# 901 錯誤版：寫入時漏掉換行，五筆資料全黏在同一行
f = open("write.txt", "w", encoding="utf-8")
for _ in range(5):
    f.write(input())  # 錯在這裡，少了 '\n'
f.close()
