-- Seed default global categories for LAKSHYA.
-- Safe to run multiple times (idempotent).

INSERT INTO public.categories (user_id, name, slug, color, icon, is_default, sort_order)
VALUES
  (NULL, 'Career', 'career', '#4F46E5', 'briefcase', TRUE, 1),
  (NULL, 'Education', 'education', '#0EA5E9', 'graduation-cap', TRUE, 2),
  (NULL, 'Fitness', 'fitness', '#10B981', 'dumbbell', TRUE, 3),
  (NULL, 'Health', 'health', '#14B8A6', 'heart-pulse', TRUE, 4),
  (NULL, 'Business', 'business', '#F59E0B', 'trending-up', TRUE, 5),
  (NULL, 'Finance', 'finance', '#22C55E', 'wallet', TRUE, 6),
  (NULL, 'Personal', 'personal', '#8B5CF6', 'user', TRUE, 7),
  (NULL, 'Relationships', 'relationships', '#EC4899', 'users', TRUE, 8),
  (NULL, 'Lifestyle', 'lifestyle', '#F97316', 'sun', TRUE, 9)
ON CONFLICT (slug) WHERE user_id IS NULL DO UPDATE
SET
  name = EXCLUDED.name,
  color = EXCLUDED.color,
  icon = EXCLUDED.icon,
  sort_order = EXCLUDED.sort_order;
