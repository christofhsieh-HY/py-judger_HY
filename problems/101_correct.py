# 101 正確版：用 rjust / ljust，寫法和標準答案不同，但輸出相同
nums = [input().strip() for _ in range(4)]

for i in (0, 2):
    print('|' + nums[i].rjust(5) + ' ' + nums[i + 1].rjust(5) + '|')
for i in (0, 2):
    print('|' + nums[i].ljust(5) + ' ' + nums[i + 1].ljust(5) + '|')
