#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
华容道（Klotski）小游戏 初版
"""

import tkinter as tk
from tkinter import messagebox
from dataclasses import dataclass
from typing import Dict, Tuple, Optional, List
import time

COLS, ROWS = 4, 5
CELL = 110
MARGIN = 12
BOARD_W = COLS * CELL + MARGIN * 2
BOARD_H = ROWS * CELL + MARGIN * 2

PALETTE = {
    "bg": "#f6f7fb",
    "grid": "#e6e8ef",
    "text": "#2b2d42",
    "cao": "#f7b267",
    "general": "#86c5d8",
    "guan": "#9fd356",
    "soldier": "#e07a5f",
    "select": "#ffd166",
}

INNER = 6  # 内边距

@dataclass
class Piece:
    key: str
    name: str
    w: int
    h: int
    col: int
    row: int
    color: str
    rect: Optional[int] = None
    label: Optional[int] = None

    def cells(self) -> List[Tuple[int, int]]:
        return [(self.col + dx, self.row + dy) for dy in range(self.h) for dx in range(self.w)]

class HuarongDao:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("华容道 - Tkinter")
        root.configure(bg=PALETTE["bg"])

        self.pieces: Dict[str, Piece] = {}
        self.grid: List[List[Optional[str]]] = [[None for _ in range(COLS)] for _ in range(ROWS)]
        self.selected: Optional[str] = None
        self.move_count = 0
        self.start_time = time.time()
        self.history: List[Dict[str, Tuple[int, int]]] = []

        top = tk.Frame(root, bg=PALETTE["bg"])
        top.pack(fill=tk.X, padx=14, pady=(14, 4))
        self.info_var = tk.StringVar(value="步数 0 | 用时 0.0s")
        info = tk.Label(top, textvariable=self.info_var, fg=PALETTE["text"], bg=PALETTE["bg"], font=("Segoe UI", 13))
        info.pack(side=tk.LEFT)
        tk.Button(top, text="撤销", command=self.undo, font=("Segoe UI", 11)).pack(side=tk.RIGHT, padx=(6,0))
        tk.Button(top, text="重置", command=self.reset, font=("Segoe UI", 11)).pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(root, width=BOARD_W, height=BOARD_H, bg=PALETTE["bg"], highlightthickness=0)
        self.canvas.pack(padx=10, pady=(0, 12))
        self.canvas.focus_set()

        # 事件绑定
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        root.bind("<Key>", self.on_key)

        # 拖拽/预览状态
        self.dragging: Optional[str] = None
        self.drag_start_xy: Optional[Tuple[int,int]] = None
        self.drag_axis: Optional[str] = None  # 'x' or 'y'
        self.drag_offset: Tuple[int,int] = (0, 0)  # 像素偏移（仅用于预览）

        self.init_pieces()
        self.draw_board()
        self.update_timer()

    def init_pieces(self):
        # 删除旧的 canvas items（如果有）以防止残留
        for p in list(self.pieces.values()):
            if p.rect is not None:
                try:
                    self.canvas.delete(p.rect)
                except Exception:
                    pass
            if p.label is not None:
                try:
                    self.canvas.delete(p.label)
                except Exception:
                    pass

        # 重置状态
        self.selected = None
        self.dragging = None
        self.drag_start_xy = None
        self.drag_axis = None
        self.drag_offset = (0, 0)

        # 初始棋子位置
        self.pieces = {
            "cao": Piece("cao", "曹", 2, 2, 1, 0, PALETTE["cao"]),
            "zhang": Piece("zhang", "张", 1, 2, 0, 0, PALETTE["general"]),
            "zhao":  Piece("zhao",  "赵", 1, 2, 3, 0, PALETTE["general"]),
            "ma":    Piece("ma",    "马", 1, 2, 0, 2, PALETTE["general"]),
            "huang": Piece("huang", "黄", 1, 2, 3, 2, PALETTE["general"]),
            "guan":  Piece("guan",  "关", 2, 1, 1, 2, PALETTE["guan"]),
            "b1": Piece("b1", "兵", 1, 1, 1, 3, PALETTE["soldier"]),
            "b2": Piece("b2", "兵", 1, 1, 2, 3, PALETTE["soldier"]),
            "b3": Piece("b3", "兵", 1, 1, 0, 4, PALETTE["soldier"]),
            "b4": Piece("b4", "兵", 1, 1, 3, 4, PALETTE["soldier"]),
        }
        self.rebuild_grid()
        self.history = []
        self.push_history()
        self.move_count = 0
        self.start_time = time.time()

    def reset(self):
        # 彻底重置并重绘（确保格线也被正确重建）
        self.init_pieces()
        self.draw_board()
        self.update_info()

    def rebuild_grid(self):
        self.grid = [[None for _ in range(COLS)] for _ in range(ROWS)]
        for k, p in self.pieces.items():
            for (c, r) in p.cells():
                self.grid[r][c] = k

    def push_history(self):
        snap = {k: (p.col, p.row) for k, p in self.pieces.items()}
        self.history.append(snap)

    def undo(self):
        if len(self.history) <= 1:
            return
        self.history.pop()
        snap = self.history[-1]
        for k, (c, r) in snap.items():
            self.pieces[k].col, self.pieces[k].row = c, r
        self.rebuild_grid()
        self.redraw_pieces()
        self.move_count = max(0, self.move_count - 1)
        self.update_info()

    def draw_board(self):
        # 重绘网格与门线
        self.canvas.delete("grid")
        for r in range(ROWS + 1):
            y = MARGIN + r * CELL
            self.canvas.create_line(MARGIN, y, MARGIN + COLS * CELL, y, fill=PALETTE["grid"], width=2, tags="grid")
        for c in range(COLS + 1):
            x = MARGIN + c * CELL
            self.canvas.create_line(x, MARGIN, x, MARGIN + ROWS * CELL, fill=PALETTE["grid"], width=2, tags="grid")
        door_x1 = MARGIN + 1 * CELL
        door_x2 = MARGIN + 3 * CELL
        door_y = MARGIN + ROWS * CELL
        self.canvas.create_line(door_x1, door_y, door_x2, door_y, fill="#3f7cac", width=6, tags="grid")
        self.redraw_pieces()

    def redraw_pieces(self):
        # 为每个piece绘制（或更新）矩形与文字
        for p in self.pieces.values():
            self.draw_piece(p)
        self.update_selection_visual()

    def draw_piece(self, p: Piece):
        # 如果当前正在拖拽此棋子，则在像素级应用 drag_offset
        offx, offy = self.drag_offset if self.dragging == p.key else (0, 0)
        x1 = MARGIN + p.col * CELL + INNER + offx
        y1 = MARGIN + p.row * CELL + INNER + offy
        x2 = MARGIN + (p.col + p.w) * CELL - INNER + offx
        y2 = MARGIN + (p.row + p.h) * CELL - INNER + offy
        if p.rect is None:
            p.rect = self.canvas.create_rectangle(x1, y1, x2, y2, fill=p.color, outline="#333", width=2)
            p.label = self.canvas.create_text((x1+x2)//2, (y1+y2)//2, text=p.name, font=("Segoe UI", 28, "bold"), fill="#1b1e2b")
        else:
            self.canvas.coords(p.rect, x1, y1, x2, y2)
            self.canvas.coords(p.label, (x1+x2)//2, (y1+y2)//2)
        self.canvas.tag_raise(p.rect)
        self.canvas.tag_raise(p.label)

    def on_click(self, e):
        self.canvas.focus_set()
        col = (e.x - MARGIN) // CELL
        row = (e.y - MARGIN) // CELL
        if 0 <= col < COLS and 0 <= row < ROWS:
            key = self.grid[row][col]
            self.selected = key
            self.update_selection_visual()
            if key:
                self.dragging = key
                self.drag_start_xy = (e.x, e.y)
                self.drag_axis = None
                self.drag_offset = (0,0)
        else:
            self.selected = None
            self.update_selection_visual()

    def on_drag(self, e):
        if not self.dragging or not self.drag_start_xy:
            return
        key = self.dragging
        p = self.pieces[key]
        dx_pix = e.x - self.drag_start_xy[0]
        dy_pix = e.y - self.drag_start_xy[1]
        # 可移动范围（单位格）
        min_dx, max_dx, min_dy, max_dy = self.movable_range(p)
        # 选择轴向
        axis = self.choose_axis(p, dx_pix, dy_pix, min_dx, max_dx, min_dy, max_dy)
        self.drag_axis = axis
        offx, offy = 0, 0
        if axis == 'x':
            offx = max(min(dx_pix, max_dx*CELL), min_dx*CELL)
        elif axis == 'y':
            offy = max(min(dy_pix, max_dy*CELL), min_dy*CELL)
        self.drag_offset = (offx, offy)
        # 更新被拖拽棋子的显示（不修改网格）
        self.drag_preview_move(p, offx, offy)

    def drag_preview_move(self, p: Piece, offx: int, offy: int):
        # 像素层面临时移动，不修改网格坐标
        x1 = MARGIN + p.col*CELL + INNER + offx
        y1 = MARGIN + p.row*CELL + INNER + offy
        x2 = MARGIN + (p.col+p.w)*CELL - INNER + offx
        y2 = MARGIN + (p.row+p.h)*CELL - INNER + offy
        if p.rect is not None:
            self.canvas.coords(p.rect, x1, y1, x2, y2)
            self.canvas.coords(p.label, (x1+x2)//2, (y1+y2)//2)
            self.canvas.tag_raise(p.rect)
            self.canvas.tag_raise(p.label)

    def drag_preview_reset(self, p: Piece):
        # 将预览位置复位到格上
        self.drag_preview_move(p, 0, 0)

    def movable_range(self, p: Piece):
        # 返回(min_dx, max_dx, min_dy, max_dy)，单位：格
        # 水平方向
        left = 0
        while True:
            new_col = p.col - (left+1)
            if new_col < 0: break
            blocked = False
            for y in range(p.h):
                occ = self.grid[p.row + y][new_col]
                if occ is not None and occ != p.key:
                    blocked = True; break
            if blocked: break
            left += 1
        right = 0
        while True:
            new_col = p.col + p.w + right
            if new_col >= COLS: break
            blocked = False
            for y in range(p.h):
                occ = self.grid[p.row + y][new_col]
                if occ is not None and occ != p.key:
                    blocked = True; break
            if blocked: break
            right += 1
        # 垂直方向
        up = 0
        while True:
            new_row = p.row - (up+1)
            if new_row < 0: break
            blocked = False
            for x in range(p.w):
                occ = self.grid[new_row][p.col + x]
                if occ is not None and occ != p.key:
                    blocked = True; break
            if blocked: break
            up += 1
        down = 0
        while True:
            new_row = p.row + p.h + down
            if new_row >= ROWS: break
            blocked = False
            for x in range(p.w):
                occ = self.grid[new_row][p.col + x]
                if occ is not None and occ != p.key:
                    blocked = True; break
            if blocked: break
            down += 1
        return (-left, right, -up, down)

    def choose_axis(self, p: Piece, dx_pix: int, dy_pix: int, min_dx: int, max_dx: int, min_dy: int, max_dy: int) -> Optional[str]:
        can_x = (min_dx < 0) or (max_dx > 0)
        can_y = (min_dy < 0) or (max_dy > 0)
        if can_x and not can_y:
            return 'x'
        if can_y and not can_x:
            return 'y'
        if not can_x and not can_y:
            return None
        # 都可移动时，根据角度/主方向选择
        if abs(dx_pix) >= abs(dy_pix):
            return 'x'
        else:
            return 'y'

    def update_selection_visual(self):
        for k, p in self.pieces.items():
            width = 4 if k == self.selected else 2
            color = PALETTE["select"] if k == self.selected else "#333"
            if p.rect is not None:
                self.canvas.itemconfigure(p.rect, width=width, outline=color)

    def can_move(self, p: Piece, dx: int, dy: int) -> bool:
        new_col = p.col + dx
        new_row = p.row + dy
        if new_col < 0 or new_row < 0 or new_col + p.w > COLS or new_row + p.h > ROWS:
            return False
        if dx == 1:
            edge = [(p.col + p.w, p.row + y) for y in range(p.h)]
        elif dx == -1:
            edge = [(p.col - 1, p.row + y) for y in range(p.h)]
        elif dy == 1:
            edge = [(p.col + x, p.row + p.h) for x in range(p.w)]
        elif dy == -1:
            edge = [(p.col + x, p.row - 1) for x in range(p.w)]
        else:
            return False
        for (c, r) in edge:
            if not (0 <= c < COLS and 0 <= r < ROWS):
                return False
            occ = self.grid[r][c]
            if occ is not None and occ != p.key:
                return False
        return True

    def try_move(self, key: str, dx: int, dy: int):
        p = self.pieces.get(key)
        if not p:
            return
        if self.can_move(p, dx, dy):
            for (c, r) in p.cells():
                self.grid[r][c] = None
            p.col += dx
            p.row += dy
            for (c, r) in p.cells():
                self.grid[r][c] = key
            self.draw_piece(p)
            self.move_count += 1
            self.push_history()
            self.update_info()
            self.check_victory()

    def on_release(self, e):
        if not self.dragging or not self.drag_start_xy:
            return
        key = self.dragging
        p = self.pieces[key]
        dx_pix = e.x - self.drag_start_xy[0]
        dy_pix = e.y - self.drag_start_xy[1]
        min_dx, max_dx, min_dy, max_dy = self.movable_range(p)
        axis = self.choose_axis(p, dx_pix, dy_pix, min_dx, max_dx, min_dy, max_dy)
        move_steps = 0
        if axis == 'x':
            clamped = max(min(dx_pix, max_dx*CELL), min_dx*CELL)
            move_steps = int(round(clamped / CELL))
        elif axis == 'y':
            clamped = max(min(dy_pix, max_dy*CELL), min_dy*CELL)
            move_steps = int(round(clamped / CELL))
        # 复位预览位置
        self.drag_preview_reset(p)
        # 执行离散步移动
        if move_steps != 0:
            step_dx, step_dy = (1 if move_steps>0 else -1, 0) if axis=='x' else (0, 1 if move_steps>0 else -1)
            for _ in range(abs(move_steps)):
                self.try_move(key, step_dx, step_dy)
        # 清理拖拽状态
        self.dragging = None
        self.drag_start_xy = None
        self.drag_axis = None
        self.drag_offset = (0,0)
        self.selected = None
        self.redraw_pieces()

    def on_key(self, e):
        if not self.selected:
            return
        keymap = {
            "Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1),
            "a": (-1, 0), "d": (1, 0), "w": (0, -1), "s": (0, 1),
        }
        if e.keysym in keymap:
            dx, dy = keymap[e.keysym]
            self.try_move(self.selected, dx, dy)
        elif e.keysym in ("BackSpace", "u"):
            self.undo()

    def check_victory(self):
        cao = self.pieces["cao"]
        if cao.col == 1 and cao.row == 3:
            elapsed = time.time() - self.start_time
            messagebox.showinfo("胜利", f"妙算神机！\n共 {self.move_count} 步，用时 {elapsed:.1f}s")

    def update_info(self):
        elapsed = time.time() - self.start_time
        self.info_var.set(f"步数 {self.move_count} | 用时 {elapsed:.1f}s")

    def update_timer(self):
        self.update_info()
        self.root.after(200, self.update_timer)


def main():
    root = tk.Tk()
    app = HuarongDao(root)
    root.mainloop()

if __name__ == "__main__":
    main()
