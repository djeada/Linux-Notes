import random
import pygame

pygame.init()
WIDTH, HEIGHT = 640, 480
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dodge")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 36)

player = pygame.Rect(WIDTH // 2 - 20, HEIGHT - 60, 40, 40)
rocks = []
score = 0
alive = True
frames = 0

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()
    if alive:
        if keys[pygame.K_LEFT]:
            player.x -= 6
        if keys[pygame.K_RIGHT]:
            player.x += 6
        player.clamp_ip(screen.get_rect())      # stay inside the window

        frames += 1
        if frames % 30 == 0:                    # a new rock every half second
            rocks.append(pygame.Rect(random.randint(0, WIDTH - 30), -30, 30, 30))
        for rock in rocks:
            rock.y += 4
        rocks = [r for r in rocks if r.top < HEIGHT]
        score = frames // 60                    # seconds survived
        if player.collidelist(rocks) != -1:
            alive = False

    screen.fill((20, 20, 40))
    pygame.draw.rect(screen, (80, 200, 120), player)
    for rock in rocks:
        pygame.draw.rect(screen, (200, 80, 80), rock)
    text = font.render(f"Score: {score}" if alive else f"Game over: {score}", True, (255, 255, 255))
    screen.blit(text, (10, 10))
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
