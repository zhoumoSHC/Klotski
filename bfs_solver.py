import numpy as np
from copy import deepcopy
from klotski import KlotskiEnv

def find_shortest_path_bfs(env, max_depth=100):
    """
    使用 BFS 搜索最短路径，返回动作序列 [(block_id, direction), ...]
    """
    from collections import deque
    visited = set()
    queue = deque()
    # 初始状态入队
    start_board = env.board.copy()
    start_pieces = deepcopy(env.pieces)
    def board_hash(board, pieces):
        """
        生成“同型棋子不可区分”的规范化哈希：
        - 以棋子尺寸 (w,h) 作为类型，将同尺寸棋子映射到同一类型编码；
        - 生成类型棋盘并序列化为字节，避免同型棋子标签置换导致的重复状态。
        """
        type_codes = {}
        next_code = 1  # 从1开始，0保留为空格
        id2type = {}
        for p in pieces:
            key = (p.w, p.h)  # 区分方向：1x2 与 2x1 不同
            if key not in type_codes:
                type_codes[key] = next_code
                next_code += 1
            id2type[p.id] = type_codes[key]
        tb = np.zeros(board.shape, dtype=np.uint8)
        for p in pieces:
            code = id2type[p.id]
            for dx in range(p.w):
                for dy in range(p.h):
                    tb[p.row + dy, p.col + dx] = code
        return tb.tobytes()
    h0 = board_hash(start_board, start_pieces)
    visited.add(h0)
    queue.append((start_board, start_pieces, []))
    
    while queue:
    
        board, pieces, path = queue.popleft()
        if len(path) > max_depth:
            continue
        
        # 调试输出：队列长度、当前步数、主块位置、合法动作数
        main_piece = next(p for p in pieces if p.id == 1)

        class DummyEnv:
            pass
        temp_env = DummyEnv()
        temp_env.board = board
        temp_env.pieces = pieces
        temp_env.board_shape = env.board_shape
        moves = KlotskiEnv.legal_moves(temp_env)
        
        for block_id, direction in moves:

            new_board = deepcopy(board)
            new_pieces = deepcopy(pieces)
            piece = next(x for x in new_pieces if x.id == block_id)
            dx, dy = [(0,-1),(0,1),(-1,0),(1,0)][direction]
            # 清除原位置
            for x in range(piece.w):
                for y in range(piece.h):
                    new_board[piece.row + y, piece.col + x] = 0
            piece.col += dx
            piece.row += dy
            for x in range(piece.w):
                for y in range(piece.h):
                    new_board[piece.row + y, piece.col + x] = piece.id
            # 入队前去重：使用棋盘哈希
            h2 = board_hash(new_board, new_pieces)


            if h2 not in visited:
                visited.add(h2)
                queue.append((new_board, new_pieces, path + [(piece.id, direction)]))

            # 判断是否成功
            if np.all(board[3:5, 1:3] == 1):
                print(f"Found solution at steps {len(path)}, path: {path}")
                print(f"Total unique states searched: {len(visited)}")
                return path
            # 主块到达 (1, 3) 时直接终止
            if main_piece.col == 1 and main_piece.row == 3:
                print(f"Main block reached exit at (1, 3) in {len(path)} steps!")
                print(f"Total unique states searched: {len(visited)}")
                return path
            

    print(f"Total unique states searched: {len(visited)}")
    return []

if __name__ == '__main__':
    env = KlotskiEnv()
    path = find_shortest_path_bfs(env, max_depth=120)
    print('最短路径动作序列:')
    for step in path:
        print(step)
    print(f'总步数: {len(path)}')
