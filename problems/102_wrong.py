# 102 錯誤版：應該取到小數點後第二位，卻只取一位
a = float(input())
b = float(input())
c = float(input())
d = float(input())
print(f'|{a:>7.1f} {b:>7.1f}|')  # 錯在這裡，應為 .2f
print(f'|{c:>7.1f} {d:>7.1f}|')
print(f'|{a:<7.1f} {b:<7.1f}|')
print(f'|{c:<7.1f} {d:<7.1f}|')
