
import math
import random
import numpy as np
import pygame

# --- Konfiguratsiya ---
COLS, ROWS = 100, 44
CW, CH = 9, 16
W, H = COLS * CW, ROWS * CH
FPS = 60

# ASCII belgilar va ranglar jadvali
CHARS = " .:*#@+-=|/\\^v<>O"
CHAR_TO_IDX = {c: i for i, c in enumerate(CHARS)}


def build_glyph_atlas():
    font = pygame.font.SysFont("consolas,couriernew,monospace", CH, bold=True)
    atlas = np.zeros((len(CHARS), CH, CW), dtype=np.float32)
    for i, ch in enumerate(CHARS):
        surf = pygame.Surface((CW, CH))
        surf.fill((0, 0, 0))
        if ch != " ":
            g = font.render(ch, True, (255, 255, 255))
            surf.blit(g, (0, 0))
        atlas[i] = pygame.surfarray.array3d(surf)[:, :, 0].T / 255.0
    return atlas


def draw_text(grid, rgb, row, col, text, color):
    for i, ch in enumerate(text):
        c = col + i
        if 0 <= row < ROWS and 0 <= c < COLS and ch in CHAR_TO_IDX:
            grid[row, c] = CHAR_TO_IDX[ch]
            rgb[row, c] = color


def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("ascii_shooter.py — ASCII Kosmik O'yin")
    clock = pygame.time.Clock()
    atlas = build_glyph_atlas()

    rng = random.Random(42)

    # Fon yulduzlari: [x, y, tezlik, belgi]
    stars = [
        [rng.uniform(0, COLS - 1), rng.uniform(1, ROWS - 2), rng.uniform(4.0, 18.0), rng.choice([".", ".", ":", "*"])]
        for _ in range(55)
    ]

    def reset_game():
        return {
            "ship_x": COLS // 2,
            "ship_y": ROWS - 4,
            "bullets": [],      # [x, y]
            "asteroids": [],    # [x, y, tezlik, hajm]
            "particles": [],    # [x, y, vx, vy, hayot]
            "score": 0,
            "lives": 3,
            "spawn_t": 0.0,
            "shoot_cd": 0.0,
            "game_over": False,
        }

    st = reset_game()
    t = 0.0

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        t += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and st["game_over"]:
                    st = reset_game()
                elif event.key == pygame.K_SPACE and not st["game_over"] and st["shoot_cd"] <= 0:
                    st["bullets"].append([float(st["ship_x"]), float(st["ship_y"] - 2)])
                    st["shoot_cd"] = 0.16

        keys = pygame.key.get_pressed()
        if not st["game_over"]:
            st["shoot_cd"] = max(0.0, st["shoot_cd"] - dt)
            move_spd = 42.0 * dt
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                st["ship_x"] = max(3.0, st["ship_x"] - move_spd)
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                st["ship_x"] = min(COLS - 4.0, st["ship_x"] + move_spd)
            if keys[pygame.K_SPACE] and st["shoot_cd"] <= 0:
                st["bullets"].append([float(st["ship_x"]), float(st["ship_y"] - 2)])
                st["shoot_cd"] = 0.16

            # Asteroid yaratish (ball oshgani sayin tezlashadi)
            st["spawn_t"] -= dt
            if st["spawn_t"] <= 0:
                diff = min(2.5, 1.0 + st["score"] / 250.0)
                st["asteroids"].append([
                    rng.uniform(3, COLS - 4),
                    1.0,
                    rng.uniform(10.0, 20.0) * diff,
                    rng.choice([1, 2]),
                ])
                st["spawn_t"] = max(0.22, 0.75 / diff)

            # O'qlar harakati
            for b in st["bullets"]:
                b[1] -= 52.0 * dt
            st["bullets"] = [b for b in st["bullets"] if b[1] > 1]

            # Asteroidlar harakati va to'qnashuvlar
            sx, sy = int(round(st["ship_x"])), st["ship_y"]
            new_asteroids = []
            for ast in st["asteroids"]:
                ast[1] += ast[2] * dt
                ax, ay, _, size = ast
                hit = False

                # O'q bilan to'qnashuv
                for b in st["bullets"]:
                    if abs(b[0] - ax) <= size + 0.6 and abs(b[1] - ay) <= 1.2:
                        hit = True
                        b[1] = -10
                        st["score"] += 10 * size
                        for _ in range(8):
                            ang = rng.uniform(0, 6.28)
                            spd = rng.uniform(6, 22)
                            st["particles"].append([ax, ay, math.cos(ang) * spd, math.sin(ang) * spd * 0.6, 0.45])
                        break

                if hit:
                    continue

                # Kema bilan to'qnashuv
                if abs(ax - sx) <= size + 1.5 and abs(ay - sy) <= 1.5:
                    st["lives"] -= 1
                    for _ in range(14):
                        ang = rng.uniform(0, 6.28)
                        spd = rng.uniform(8, 26)
                        st["particles"].append([sx, sy, math.cos(ang) * spd, math.sin(ang) * spd * 0.6, 0.6])
                    if st["lives"] <= 0:
                        st["game_over"] = True
                    continue

                if ast[1] < ROWS - 2:
                    new_asteroids.append(ast)

            st["asteroids"] = new_asteroids
            st["bullets"] = [b for b in st["bullets"] if b[1] > 1]

        # Portlash zarrachalari
        for p in st["particles"]:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        st["particles"] = [p for p in st["particles"] if p[4] > 0]

        # --- ASCII Kadrni chizish ---
        grid = np.zeros((ROWS, COLS), dtype=np.int32)
        rgb = np.zeros((ROWS, COLS, 3), dtype=np.float32)

        # 1. Yulduzlar
        for star in stars:
            star[1] += star[2] * dt
            if star[1] >= ROWS - 1:
                star[1] = 1.0
                star[0] = rng.uniform(0, COLS - 1)
            r, c = int(star[1]), int(star[0])
            grid[r, c] = CHAR_TO_IDX[star[3]]
            rgb[r, c] = (0.35, 0.42, 0.65)

        # 2. Portlash zarrachalari
        for px, py, _, _, life in st["particles"]:
            r, c = int(round(py)), int(round(px))
            if 1 <= r < ROWS - 1 and 0 <= c < COLS:
                grid[r, c] = CHAR_TO_IDX["*" if life > 0.2 else "."]
                rgb[r, c] = (1.0, 0.55 * (life / 0.5), 0.15)

        # 3. O'qlar
        for bx, by in st["bullets"]:
            r, c = int(round(by)), int(round(bx))
            if 1 <= r < ROWS - 1 and 0 <= c < COLS:
                grid[r, c] = CHAR_TO_IDX["|"]
                rgb[r, c] = (0.3, 1.0, 0.95)

        # 4. Asteroidlar
        for ax, ay, _, size in st["asteroids"]:
            r, c = int(round(ay)), int(round(ax))
            if size == 1:
                draw_text(grid, rgb, r, c - 1, "<O>", (0.90, 0.45, 0.30))
            else:
                draw_text(grid, rgb, r - 1, c - 1, "/#\\", (1.0, 0.35, 0.25))
                draw_text(grid, rgb, r, c - 2, "<@@@>", (0.95, 0.25, 0.20))
                draw_text(grid, rgb, r + 1, c - 1, "\\#/", (0.85, 0.20, 0.18))

        # 5. Kosmik kema
        if not st["game_over"]:
            sx, sy = int(round(st["ship_x"])), st["ship_y"]
            draw_text(grid, rgb, sy - 1, sx, "^", (0.4, 1.0, 0.5))
            draw_text(grid, rgb, sy, sx - 2, "/=O=\\", (0.3, 0.9, 1.0))
            flame = "v" if int(t * 25) % 2 == 0 else ":"
            draw_text(grid, rgb, sy + 1, sx, flame, (1.0, 0.7, 0.2))

        # 6. Yuqori HUD paneli
        hud_left = f" BALL: {st['score']}   JON: {'*' * st['lives']} "
        hud_right = " [A/D yoki <-/->: Yurish | SPACE: Otish] "
        draw_text(grid, rgb, 0, 1, hud_left, (0.95, 0.95, 0.45))
        draw_text(grid, rgb, 0, COLS - len(hud_right) - 1, hud_right, (0.65, 0.75, 0.85))

        if st["game_over"]:
            msg1 = "=== O'YIN TUGADI ==="
            msg2 = f"YAKUNIY BALL: {st['score']}  |  Qayta boshlash: [R]"
            draw_text(grid, rgb, ROWS // 2 - 1, (COLS - len(msg1)) // 2, msg1, (1.0, 0.25, 0.25))
            draw_text(grid, rgb, ROWS // 2 + 1, (COLS - len(msg2)) // 2, msg2, (1.0, 0.9, 0.4))

        # Vektorlashtirilgan ASCII render
        masks = atlas[grid]
        frame = (masks[..., None] * np.clip(rgb, 0.0, 1.0)[:, :, None, None, :] * 255.0).astype(np.uint8)
        frame = frame.transpose(0, 2, 1, 3, 4).reshape(H, W, 3)
        pygame.surfarray.blit_array(screen, frame.transpose(1, 0, 2))
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
