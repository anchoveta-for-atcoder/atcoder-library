class RandomDeque:
    def __init__(self, capacity):
        self.array = [None] * capacity
        self.capacity = capacity
        self.left = 0
        self.size = 0

    def append(self, x):
        if self.size == self.capacity:
            raise IndexError("キューはもう満杯です。追加できません")
        self.array[(self.left + self.size) % self.capacity] = x
        self.size += 1

    def appendleft(self, x):
        if self.size == self.capacity:
            raise IndexError("キューはもう満杯です。追加できません")
        self.left  = (self.left - 1) % self.capacity
        self.array[self.left % self.capacity] = x
        self.size += 1

    def pop(self):
        if self.size <= 0:
            raise IndexError("キューの中身がありません")
        popped = self.array[(self.left + (self.size - 1)) % self.capacity]
        self.size -=1
        return popped
    
    def popleft(self):
        if self.size <= 0:
            raise IndexError("キューの中身がありません")
        popped = self.array[self.left % self.capacity]
        self.size -= 1
        self.left  = (self.left + 1) % self.capacity
        return popped

    def __getitem__(self,i):
        if not -self.size <= i < self.size:
            raise IndexError("キューの範囲を超えています")
        if i >= 0:
            que_index = (self.left + i) % self.capacity
        else:
            que_index = (self.left + self.size + i) % self.capacity

        return self.array[que_index]

    def __setitem__(self, i, x):
        if not -self.size <= i < self.size:
            raise IndexError("キューの範囲を超えています")
        if i >= 0:
            que_index = (self.left + i) % self.capacity
        else:
            que_index = (self.left + self.size + i) % self.capacity

        self.array[que_index] = x

    def __len__(self):
        return self.size
