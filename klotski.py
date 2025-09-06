import gymnasium as gym
from gymnasium import spaces
import numpy as np

class Piece:
    def __init__(self, id, name, w, h, col, row):
        self.id = id
        self.name = name
        self.w = w
        self.h = h
        self.col = col
        self.row = row

class KlotskiEnv(gym.Env):
    def legal_moves(self):
        """
        返回所有合法动作列表 [(block_id, direction), ...]
        """
        moves = []
        dir_map = {0: (0, -1), 1: (0, 1), 2: (-1, 0), 3: (1, 0)}
        for p in self.pieces:
            for direction, (dx, dy) in dir_map.items():
                can_move = True
                for x in range(p.w):
                    for y in range(p.h):
                        nx = p.col + x + dx
                        ny = p.row + y + dy
                        if nx < 0 or nx >= self.board_shape[1] or ny < 0 or ny >= self.board_shape[0]:
                            can_move = False
                            continue
                        if dx == 1 and x == p.w - 1:
                            if nx >= 0 and nx < self.board_shape[1]:
                                if self.board[p.row + y, nx] not in (0, p.id):
                                    can_move = False
                            else:
                                can_move = False
                        if dx == -1 and x == 0:
                            if nx >= 0 and nx < self.board_shape[1]:
                                if self.board[p.row + y, nx] not in (0, p.id):
                                    can_move = False
                            else:
                                can_move = False
                        if dy == 1 and y == p.h - 1:
                            if ny >= 0 and ny < self.board_shape[0]:
                                if self.board[ny, p.col + x] not in (0, p.id):
                                    can_move = False
                            else:
                                can_move = False
                        if dy == -1 and y == 0:
                            if ny >= 0 and ny < self.board_shape[0]:
                                if self.board[ny, p.col + x] not in (0, p.id):
                                    can_move = False
                            else:
                                can_move = False
                if can_move:
                    moves.append((p.id, direction))
        return moves
    """
    Klotski (华容道) Gym 环境
    棋盘用 5x4 二维数组表示，0 表示空位，1~N 表示不同的块
    动作空间: (块编号, 方向)，方向 0=上, 1=下, 2=左, 3=右
    """
    metadata = {'render.modes': ['human']}

    def __init__(self, N=10):
        super(KlotskiEnv, self).__init__()
        self.N = N  # 块数量
        self.board_shape = (5, 4)
        self.observation_space = spaces.Box(low=0, high=N, shape=self.board_shape, dtype=np.int32)
        self.action_space = spaces.MultiDiscrete([N+1, 4])
        self.reset()

    def reset(self):
        # 初始化棋子对象列表
        self.pieces = [
            Piece(1, '曹', 2, 2, 1, 0),
            Piece(2, '张', 1, 2, 0, 0),
            Piece(3, '赵', 1, 2, 3, 0),
            Piece(4, '马', 1, 2, 0, 2),
            Piece(5, '黄', 1, 2, 3, 2),
            Piece(6, '关', 2, 1, 1, 2),
            Piece(7, '兵', 1, 1, 1, 3),
            Piece(8, '兵', 1, 1, 2, 3),
            Piece(9, '兵', 1, 1, 0, 4),
            Piece(10, '兵', 1, 1, 3, 4),
        ]
        # 构建棋盘二维数组
        self.board = np.zeros(self.board_shape, dtype=np.int32)
        for p in self.pieces:
            for dx in range(p.w):
                for dy in range(p.h):
                    self.board[p.row+dy, p.col+dx] = p.id
        self.steps = 0
        return self.board.copy()

    def step(self, action):
        block_id, direction = action
        reward = -1
        done = False
        info = {}
        block_id, direction = action
        piece = next((p for p in self.pieces if p.id == block_id), None)
        if piece is None:
            info['error'] = 'Invalid block id'
            return self.board.copy(), reward, done, info
        # 方向偏移量: 上, 下, 左, 右
        dir_map = {0: (0, -1), 1: (0, 1), 2: (-1, 0), 3: (1, 0)}
        if direction not in dir_map:
            info['error'] = 'Invalid direction'
            return self.board.copy(), reward, done, info
        dx, dy = dir_map[direction]
        # 检查目标区域是否为空且不越界
        can_move = True
        for x in range(piece.w):
            for y in range(piece.h):
                nx = piece.col + x + dx
                ny = piece.row + y + dy
                if nx < 0 or nx >= self.board_shape[1] or ny < 0 or ny >= self.board_shape[0]:
                    can_move = False
                # 只检查移动方向边缘
                if dx == 1 and x == piece.w - 1:
                    if self.board[piece.row + y, piece.col + x + dx] not in (0, piece.id):
                        can_move = False
                if dx == -1 and x == 0:
                    if self.board[piece.row + y, piece.col + x + dx] not in (0, piece.id):
                        can_move = False
                if dy == 1 and y == piece.h - 1:
                    if self.board[piece.row + y + dy, piece.col + x] not in (0, piece.id):
                        can_move = False
                if dy == -1 and y == 0:
                    if self.board[piece.row + y + dy, piece.col + x] not in (0, piece.id):
                        can_move = False
        if can_move:
            # 清除原位置
            for x in range(piece.w):
                for y in range(piece.h):
                    self.board[piece.row + y, piece.col + x] = 0
            piece.col += dx
            piece.row += dy
            # 更新新位置
            for x in range(piece.w):
                for y in range(piece.h):
                    self.board[piece.row + y, piece.col + x] = piece.id
        else:
            info['error'] = 'Move blocked'
        # 判断是否成功
        if self._is_solved():
            reward = 100
            done = True
        self.steps += 1
        return self.board.copy(), reward, done, info

    def _is_solved(self):
        # 判断主块是否到达目标位置（以1为主块，底部中间为目标）
        return np.all(self.board[3:5, 1:3] == 1)

    def render(self, mode='human'):
        if mode == 'terminal':
            # 终端字符画渲染
            board = self.board
            # 构建棋盘字符
            lines = []
            for r in range(self.board_shape[0]):
                line = ''
                for c in range(self.board_shape[1]):
                    v = board[r, c]
                    if v == 0:
                        line += ' . '
                    else:
                        line += f'{v:2d} '
                lines.append(line)
            print('\n'.join(lines))
            print('-' * (self.board_shape[1] * 3))
        else:
            # Tkinter GUI 渲染
            if not hasattr(self, '_tk_root') or self._tk_root is None:
                import tkinter as tk
                self._tk_root = tk.Tk()
                self._tk_root.title('Klotski - Gym Render')
                self._canvas = tk.Canvas(self._tk_root, width=4*110+24, height=5*110+24, bg='#f6f7fb', highlightthickness=0)
                self._canvas.pack()
                self._tk_root.protocol('WM_DELETE_WINDOW', self.close)
            self._canvas.delete('all')
            # 绘制网格
            for r in range(6):
                y = 12 + r * 110
                self._canvas.create_line(12, y, 12 + 4 * 110, y, fill='#e6e8ef', width=2)
            for c in range(5):
                x = 12 + c * 110
                self._canvas.create_line(x, 12, x, 12 + 5 * 110, fill='#e6e8ef', width=2)
            # 绘制门线
            self._canvas.create_line(122, 12+5*110, 342, 12+5*110, fill='#3f7cac', width=6)
            # 绘制棋子（只画一次，按尺寸）
            PALETTE = {
                1: '#f7b267', 2: '#86c5d8', 3: '#86c5d8', 4: '#86c5d8', 5: '#86c5d8',
                6: '#9fd356', 7: '#e07a5f', 8: '#e07a5f', 9: '#e07a5f', 10: '#e07a5f',
            }
            for p in self.pieces:
                color = PALETTE.get(p.id, '#cccccc')
                x1 = 12 + p.col * 110 + 6
                y1 = 12 + p.row * 110 + 6
                x2 = 12 + (p.col + p.w) * 110 - 6
                y2 = 12 + (p.row + p.h) * 110 - 6
                self._canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline='#333', width=2)
                self._canvas.create_text((x1+x2)//2, (y1+y2)//2, text=str(p.id), font=('Segoe UI', 28, 'bold'), fill='#1b1e2b')
            self._tk_root.update()

    def close(self):
        pass
