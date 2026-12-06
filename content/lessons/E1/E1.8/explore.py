parameters = 10_000_000
bytes_32 = parameters * 32 / 8
bytes_4 = parameters * 4 / 8
compression = bytes_32 / bytes_4
print(bytes_32, bytes_4, compression)
