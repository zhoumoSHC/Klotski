from klotski import KlotskiEnv

def main():
    env = KlotskiEnv(N=10)
    obs = env.reset()
    done = False
    print("欢迎体验华容道！输入格式：块编号 方向 (如: 1 1 表示主块向下)")
    env.render()
    while not done:
        try:
            user_input = input("请输入动作 (块编号 方向)：")
            if user_input.lower() in ('q', 'quit', 'exit'):
                print("已退出游戏。")
                break
            parts = user_input.strip().split()
            if len(parts) != 2:
                print("格式错误，请输入: 块编号 方向")
                continue
            block_id = int(parts[0])
            direction = int(parts[1])
            if not (0 <= block_id <= 10 and 0 <= direction <= 3):
                print("块编号或方向超出范围！")
                continue
            obs, reward, done, info = env.step([block_id, direction])
            env.render()
            print(f"Reward: {reward}, Done: {done}")
            if done:
                print("游戏结束！")
        except Exception as e:
            print(f"输入错误: {e}")
    env.close()

if __name__ == "__main__":
    main()
