# 101 錯誤版：前兩列應該靠右對齊，卻寫成靠左
a = int(input())
b = int(input())
c = int(input())
d = int(input())
print(f'|{a:<5} {b:<5}|')  # 錯在這裡，應為 >5
print(f'|{c:<5} {d:<5}|')  # 錯在這裡，應為 >5
print(f'|{a:<5} {b:<5}|')
print(f'|{c:<5} {d:<5}|')
