# 901 正確版：一次寫一行，寫法和標準答案不同，但檔案內容相同
f = open("write.txt", "w", encoding="utf-8")
for _ in range(5):
    print(input(), file=f)
f.close()
