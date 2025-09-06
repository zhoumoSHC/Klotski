import json
import sys
import time
from typing import List, Tuple, Union, Optional

from klotski import KlotskiEnv
from bfs_solver import find_shortest_path_bfs


DirectionNames = {0: "上", 1: "下", 2: "左", 3: "右"}


def parse_actions_from_file(path: str) -> List[Tuple[int, int]]:
    """
    Supported formats:
    - JSON array: [[block_id, direction], ...]
    - Text lines: "<block_id> <direction>" per line, # comments allowed
    """
    text = open(path, "r", encoding="utf-8").read().strip()
    # Try JSON first
    try:
        data = json.loads(text)
        return normalize_actions(data)
    except Exception:
        pass
    # Fallback: parse lines
    actions: List[Tuple[int, int]] = []
    for i, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"Invalid line {i}: '{line}' (expected: '<block_id> <direction>')")
        try:
            b, d = int(parts[0]), int(parts[1])
        except Exception:
            raise ValueError(f"Invalid integers at line {i}: '{line}'")
        actions.append((b, d))
    return actions


def normalize_actions(data: Union[List, Tuple]) -> List[Tuple[int, int]]:
    actions: List[Tuple[int, int]] = []
    for idx, item in enumerate(data):
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError(f"Invalid action at index {idx}: {item} (expected [block_id, direction])")
        b, d = item
        b = int(b)
        d = int(d)
        if not (0 <= d <= 3):
            raise ValueError(f"Invalid direction {d} at index {idx}; expected 0..3")
        actions.append((b, d))
    return actions


def replay(actions: List[Tuple[int, int]], delay: float = 0.0, pause: bool = False) -> None:
    env = KlotskiEnv()
    env.reset()
    print("初始棋盘:")
    env.render(mode='terminal')
    print()
    for i, (block_id, direction) in enumerate(actions, start=1):
        name = DirectionNames.get(direction, str(direction))
        print(f"Step {i}: 执行动作 (块={block_id}, 方向={direction}:{name})")
        obs, reward, done, info = env.step((block_id, direction))
        if 'error' in info:
            print(f"  警告: {info['error']}")
        env.render(mode='terminal')
        print(f"  Reward: {reward}, Done: {done}")
        if done:
            print(f"完成！总步数: {i}")
            break
        if pause:
            try:
                input("按回车继续...")
            except KeyboardInterrupt:
                print("\n中断。")
                break
        elif delay > 0:
            try:
                time.sleep(delay)
            except KeyboardInterrupt:
                print("\n中断。")
                break


def replay_gui(actions: List[Tuple[int, int]], delay: float = 0.5, pause: bool = False) -> None:
    env = KlotskiEnv()
    env.reset()
    env.render()  # GUI 模式
    for i, (block_id, direction) in enumerate(actions, start=1):
        obs, reward, done, info = env.step((block_id, direction))
        env.render()
        if done:
            break
        if pause:
            try:
                input("按回车继续...")
            except KeyboardInterrupt:
                break
        elif delay > 0:
            try:
                time.sleep(delay)
            except KeyboardInterrupt:
                break


def solve_shortest_path(max_depth: int = 120) -> List[Tuple[int, int]]:
    env = KlotskiEnv()
    return find_shortest_path_bfs(env, max_depth=max_depth)


def solve_and_replay_gui(max_depth: int = 120, delay: float = 0.5, pause: bool = False) -> Optional[List[Tuple[int, int]]]:
    path = solve_shortest_path(max_depth=max_depth)
    if not path:
        return None
    replay_gui(path, delay=delay, pause=pause)
    return path


def main() -> int:
    """简化入口：求最短路径并用 Tkinter 回放。无命令行参数。"""
    try:
        path = solve_shortest_path(max_depth=120)
        if not path:
            return 1
        replay_gui(path, delay=0.5, pause=False)
    except Exception:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
