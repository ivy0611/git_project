"""
貪食蛇主程式（Python + tkinter）

特色玩法：
1. 傳送門：蛇頭進入藍色或紫色傳送門後，會從另一個傳送門出來。
2. 黃金蘋果：每吃滿 5 顆普通蘋果，限時出現黃金蘋果，吃到可得 50 分並增加 3 節身體。

操作方式：
- 方向鍵或 W、A、S、D：控制蛇移動
- 空白鍵：暫停／繼續
- R：重新開始
"""

import random
import tkinter as tk


# -------------------- 基本設定 --------------------
CELL_SIZE = 24          # 每一格的像素大小
COLUMNS = 25            # 遊戲區寬度（格）
ROWS = 25               # 遊戲區高度（格）
BOARD_WIDTH = CELL_SIZE * COLUMNS
BOARD_HEIGHT = CELL_SIZE * ROWS
INFO_HEIGHT = 70        # 上方資訊區高度

START_SPEED = 180       # 初始移動間隔（毫秒，數字越小越快）
MIN_SPEED = 80          # 最快移動間隔
SPEED_STEP = 10         # 每升一級減少的毫秒數

GOLDEN_APPLE_TIME = 8   # 黃金蘋果存在秒數
GOLDEN_APPLE_SCORE = 50
GOLDEN_APPLE_GROWTH = 3

# 兩個固定位置的傳送門
PORTALS = [(3, 3), (COLUMNS - 4, ROWS - 4)]


class SnakeGame:
    def __init__(self, root):
        self.root = root
        self.root.title("貪食蛇：傳送門與黃金蘋果")
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(
            root,
            width=BOARD_WIDTH,
            height=BOARD_HEIGHT + INFO_HEIGHT,
            bg="#17251c",
            highlightthickness=0,
        )
        self.canvas.pack()

        # 鍵盤操作
        self.root.bind("<Up>", lambda event: self.change_direction((0, -1)))
        self.root.bind("<Down>", lambda event: self.change_direction((0, 1)))
        self.root.bind("<Left>", lambda event: self.change_direction((-1, 0)))
        self.root.bind("<Right>", lambda event: self.change_direction((1, 0)))
        self.root.bind("<w>", lambda event: self.change_direction((0, -1)))
        self.root.bind("<s>", lambda event: self.change_direction((0, 1)))
        self.root.bind("<a>", lambda event: self.change_direction((-1, 0)))
        self.root.bind("<d>", lambda event: self.change_direction((1, 0)))
        self.root.bind("<space>", self.toggle_pause)
        self.root.bind("<r>", lambda event: self.reset_game())
        self.root.bind("<R>", lambda event: self.reset_game())

        self.after_id = None
        self.reset_game()

    # -------------------- 遊戲初始化 --------------------
    def reset_game(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)

        center_x = COLUMNS // 2
        center_y = ROWS // 2
        self.snake = [
            (center_x, center_y),
            (center_x - 1, center_y),
            (center_x - 2, center_y),
        ]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.score = 0
        self.level = 1
        self.speed = START_SPEED
        self.normal_food_count = 0
        self.growth_remaining = 0

        self.food = self.random_empty_position()
        self.golden_apple = None
        self.golden_time_left = 0
        self.portal_cooldown = 0

        self.paused = False
        self.game_over = False

        self.draw_game()
        self.after_id = self.root.after(self.speed, self.update_game)

    def random_empty_position(self):
        """找一個沒有被蛇、食物、黃金蘋果或傳送門占用的位置。"""
        occupied = set(self.snake)
        occupied.update(PORTALS)

        if hasattr(self, "food") and self.food is not None:
            occupied.add(self.food)
        if hasattr(self, "golden_apple") and self.golden_apple is not None:
            occupied.add(self.golden_apple)

        empty_positions = [
            (x, y)
            for x in range(COLUMNS)
            for y in range(ROWS)
            if (x, y) not in occupied
        ]

        if not empty_positions:
            return None
        return random.choice(empty_positions)

    # -------------------- 操作 --------------------
    def change_direction(self, new_direction):
        if self.game_over:
            return

        current_x, current_y = self.direction
        new_x, new_y = new_direction

        # 避免蛇直接反方向移動、撞到自己的脖子
        if (current_x + new_x, current_y + new_y) != (0, 0):
            self.next_direction = new_direction

    def toggle_pause(self, event=None):
        if self.game_over:
            return
        self.paused = not self.paused
        self.draw_game()

    # -------------------- 遊戲更新 --------------------
    def update_game(self):
        if not self.paused and not self.game_over:
            self.move_snake()
            self.update_golden_apple_timer()
            self.draw_game()

        if not self.game_over:
            self.after_id = self.root.after(self.speed, self.update_game)

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        direction_x, direction_y = self.direction
        new_head = (head_x + direction_x, head_y + direction_y)

        # 特色玩法一：傳送門
        # 冷卻時間可以避免蛇剛傳送完又立刻被傳回去。
        if self.portal_cooldown > 0:
            self.portal_cooldown -= 1
        elif new_head in PORTALS:
            portal_index = PORTALS.index(new_head)
            other_portal = PORTALS[1 - portal_index]
            new_head = (
                other_portal[0] + direction_x,
                other_portal[1] + direction_y,
            )
            self.portal_cooldown = 3

        # 撞牆或撞到自己，遊戲結束
        hit_wall = not (0 <= new_head[0] < COLUMNS and 0 <= new_head[1] < ROWS)
        hit_body = new_head in self.snake[:-1]

        if hit_wall or hit_body:
            self.game_over = True
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.eat_normal_food()
        elif self.golden_apple is not None and new_head == self.golden_apple:
            self.eat_golden_apple()
        elif self.growth_remaining > 0:
            # 吃到黃金蘋果後，連續幾步不移除尾巴，讓身體變長。
            self.growth_remaining -= 1
        else:
            self.snake.pop()

    def eat_normal_food(self):
        self.score += 10
        self.normal_food_count += 1
        self.food = self.random_empty_position()

        # 每吃 5 顆普通蘋果升一級並加快速度
        if self.normal_food_count % 5 == 0:
            self.level += 1
            self.speed = max(MIN_SPEED, START_SPEED - (self.level - 1) * SPEED_STEP)

            # 特色玩法二：限時黃金蘋果
            if self.golden_apple is None:
                self.golden_apple = self.random_empty_position()
                self.golden_time_left = GOLDEN_APPLE_TIME

    def eat_golden_apple(self):
        self.score += GOLDEN_APPLE_SCORE
        self.growth_remaining += GOLDEN_APPLE_GROWTH
        self.golden_apple = None
        self.golden_time_left = 0

    def update_golden_apple_timer(self):
        if self.golden_apple is None:
            return

        # update_game 每隔 speed 毫秒執行一次，所以用比例換算倒數。
        self.golden_time_left -= self.speed / 1000

        if self.golden_time_left <= 0:
            self.golden_apple = None
            self.golden_time_left = 0

    # -------------------- 畫面繪製 --------------------
    def draw_game(self):
        self.canvas.delete("all")
        self.draw_info()
        self.draw_board()
        self.draw_portals()
        self.draw_food()
        self.draw_snake()

        if self.paused:
            self.draw_center_message("已暫停", "按空白鍵繼續")

        if self.game_over:
            self.draw_center_message(
                "遊戲結束",
                f"最終分數：{self.score}　按 R 重新開始",
            )

    def draw_info(self):
        self.canvas.create_rectangle(
            0, 0, BOARD_WIDTH, INFO_HEIGHT, fill="#101a13", outline=""
        )
        self.canvas.create_text(
            16,
            18,
            anchor="w",
            text=f"分數：{self.score}　等級：{self.level}　長度：{len(self.snake)}",
            fill="white",
            font=("Microsoft JhengHei", 14, "bold"),
        )

        if self.golden_apple is not None:
            status = f"黃金蘋果出現！剩下 {max(0, self.golden_time_left):.1f} 秒"
            status_color = "#ffd54f"
        else:
            remaining = 5 - (self.normal_food_count % 5)
            status = f"再吃 {remaining} 顆普通蘋果，黃金蘋果就會出現"
            status_color = "#c8e6c9"

        self.canvas.create_text(
            16,
            46,
            anchor="w",
            text=status,
            fill=status_color,
            font=("Microsoft JhengHei", 11),
        )
        self.canvas.create_text(
            BOARD_WIDTH - 16,
            46,
            anchor="e",
            text="方向鍵／WASD 移動　空白鍵暫停　R 重開",
            fill="#b0bec5",
            font=("Microsoft JhengHei", 10),
        )

    def draw_board(self):
        for x in range(COLUMNS):
            for y in range(ROWS):
                color = "#1d3124" if (x + y) % 2 == 0 else "#213a2a"
                left = x * CELL_SIZE
                top = INFO_HEIGHT + y * CELL_SIZE
                self.canvas.create_rectangle(
                    left,
                    top,
                    left + CELL_SIZE,
                    top + CELL_SIZE,
                    fill=color,
                    outline="",
                )

    def cell_bounds(self, position, padding=2):
        x, y = position
        left = x * CELL_SIZE + padding
        top = INFO_HEIGHT + y * CELL_SIZE + padding
        right = (x + 1) * CELL_SIZE - padding
        bottom = INFO_HEIGHT + (y + 1) * CELL_SIZE - padding
        return left, top, right, bottom

    def draw_portals(self):
        portal_colors = ["#29b6f6", "#ab47bc"]
        for position, color in zip(PORTALS, portal_colors):
            left, top, right, bottom = self.cell_bounds(position, padding=1)
            self.canvas.create_oval(
                left, top, right, bottom, outline=color, width=4
            )
            self.canvas.create_oval(
                left + 6,
                top + 6,
                right - 6,
                bottom - 6,
                fill=color,
                outline="",
            )

    def draw_food(self):
        if self.food is not None:
            left, top, right, bottom = self.cell_bounds(self.food, padding=4)
            self.canvas.create_oval(
                left, top, right, bottom, fill="#ef5350", outline="#ffcdd2", width=2
            )
            # 蘋果葉子
            self.canvas.create_line(
                (left + right) / 2,
                top,
                (left + right) / 2 + 5,
                top - 5,
                fill="#66bb6a",
                width=3,
            )

        if self.golden_apple is not None:
            left, top, right, bottom = self.cell_bounds(
                self.golden_apple, padding=3
            )
            self.canvas.create_oval(
                left,
                top,
                right,
                bottom,
                fill="#ffd54f",
                outline="#fff59d",
                width=3,
            )
            self.canvas.create_text(
                (left + right) / 2,
                (top + bottom) / 2,
                text="★",
                fill="#8d6e00",
                font=("Microsoft JhengHei", 12, "bold"),
            )

    def draw_snake(self):
        for index, position in enumerate(self.snake):
            left, top, right, bottom = self.cell_bounds(position, padding=1)
            color = "#aeea00" if index == 0 else "#43a047"
            self.canvas.create_rectangle(
                left,
                top,
                right,
                bottom,
                fill=color,
                outline="#1b5e20",
                width=1,
            )

            # 蛇頭眼睛
            if index == 0:
                eye_radius = 2.5
                center_x = (left + right) / 2
                center_y = (top + bottom) / 2
                direction_x, direction_y = self.direction

                # 依移動方向調整眼睛位置
                offset_x = direction_x * 4
                offset_y = direction_y * 4
                side_x = direction_y * 5
                side_y = direction_x * 5

                for sign in (-1, 1):
                    eye_x = center_x + offset_x + sign * side_x
                    eye_y = center_y + offset_y + sign * side_y
                    self.canvas.create_oval(
                        eye_x - eye_radius,
                        eye_y - eye_radius,
                        eye_x + eye_radius,
                        eye_y + eye_radius,
                        fill="#102010",
                        outline="",
                    )

    def draw_center_message(self, title, subtitle):
        center_x = BOARD_WIDTH / 2
        center_y = INFO_HEIGHT + BOARD_HEIGHT / 2

        self.canvas.create_rectangle(
            center_x - 170,
            center_y - 65,
            center_x + 170,
            center_y + 65,
            fill="#000000",
            outline="#aeea00",
            width=2,
            stipple="gray50",
        )
        self.canvas.create_text(
            center_x,
            center_y - 22,
            text=title,
            fill="white",
            font=("Microsoft JhengHei", 24, "bold"),
        )
        self.canvas.create_text(
            center_x,
            center_y + 24,
            text=subtitle,
            fill="#e8f5e9",
            font=("Microsoft JhengHei", 12),
        )


def main():
    root = tk.Tk()
    SnakeGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()
