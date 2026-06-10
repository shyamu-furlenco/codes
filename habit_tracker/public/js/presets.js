// Preset habit library — one-click add from the Habits view.
// goal omitted = simple check-off, daily. quantity goals carry target + unit.
'use strict';

const PRESET_COLORS = [
  '#7c8cff', '#4fc3f7', '#4ade80', '#fbbf24', '#fb923c',
  '#f472b6', '#a78bfa', '#2dd4bf', '#f87171', '#84cc16',
];

const PRESETS = {
  'Health': [
    { name: 'Drink water', emoji: '💧', goal: { type: 'quantity', target: 8, unit: 'glasses' } },
    { name: 'Take vitamins', emoji: '💊' },
    { name: 'Stretch', emoji: '🤸' },
    { name: 'Walk 10k steps', emoji: '🚶' },
    { name: 'No smoking', emoji: '🚭' },
    { name: 'Floss', emoji: '🦷' },
    { name: 'Skincare routine', emoji: '🧴' },
    { name: 'Posture check', emoji: '🪑' },
  ],
  'Fitness': [
    { name: 'Workout', emoji: '🏋️', frequency: { type: 'timesPerWeek', count: 4 } },
    { name: 'Run', emoji: '🏃', frequency: { type: 'timesPerWeek', count: 3 } },
    { name: 'Push-ups', emoji: '💪', goal: { type: 'quantity', target: 30, unit: 'reps' } },
    { name: 'Yoga', emoji: '🧘', frequency: { type: 'timesPerWeek', count: 3 } },
    { name: 'Cycling', emoji: '🚴', frequency: { type: 'timesPerWeek', count: 2 } },
    { name: 'Swim', emoji: '🏊', frequency: { type: 'timesPerWeek', count: 2 } },
    { name: 'Plank', emoji: '⏱️', goal: { type: 'quantity', target: 3, unit: 'min' } },
  ],
  'Nutrition': [
    { name: 'Eat fruit', emoji: '🍎' },
    { name: 'Eat vegetables', emoji: '🥦' },
    { name: 'No junk food', emoji: '🍔' },
    { name: 'No sugar', emoji: '🧁' },
    { name: 'Cook at home', emoji: '🍳' },
    { name: 'Protein with every meal', emoji: '🍗' },
    { name: 'No late-night snacking', emoji: '🌙' },
  ],
  'Sleep': [
    { name: 'Sleep by 11pm', emoji: '😴' },
    { name: 'Wake up early', emoji: '🌅' },
    { name: '8 hours of sleep', emoji: '🛏️', goal: { type: 'quantity', target: 8, unit: 'hours' } },
    { name: 'No screens before bed', emoji: '📵' },
    { name: 'No caffeine after 2pm', emoji: '☕' },
  ],
  'Mindfulness': [
    { name: 'Meditate', emoji: '🧠', goal: { type: 'quantity', target: 10, unit: 'min' } },
    { name: 'Gratitude journal', emoji: '🙏' },
    { name: 'Deep breathing', emoji: '🌬️' },
    { name: 'Journal', emoji: '📓' },
    { name: 'Prayer', emoji: '🕊️' },
    { name: 'Spend time in nature', emoji: '🌳', frequency: { type: 'timesPerWeek', count: 3 } },
  ],
  'Productivity': [
    { name: 'Plan the day', emoji: '🗓️' },
    { name: 'Deep work session', emoji: '🎯', goal: { type: 'quantity', target: 2, unit: 'hours' } },
    { name: 'Inbox zero', emoji: '📥' },
    { name: 'No procrastination', emoji: '⏳' },
    { name: 'Review the day', emoji: '📝' },
    { name: 'Wake up without snoozing', emoji: '⏰' },
    { name: 'Tidy desk', emoji: '🧹' },
  ],
  'Learning': [
    { name: 'Read', emoji: '📚', goal: { type: 'quantity', target: 20, unit: 'pages' } },
    { name: 'Practice a language', emoji: '🗣️' },
    { name: 'Code / side project', emoji: '💻' },
    { name: 'Listen to a podcast', emoji: '🎧' },
    { name: 'Learn something new', emoji: '🧩' },
    { name: 'Practice an instrument', emoji: '🎸', goal: { type: 'quantity', target: 20, unit: 'min' } },
    { name: 'Watch an educational video', emoji: '🎬' },
  ],
  'Finance': [
    { name: 'Track expenses', emoji: '🧾' },
    { name: 'No impulse buying', emoji: '🛍️' },
    { name: 'Save money', emoji: '🏦' },
    { name: 'Review budget', emoji: '📊', frequency: { type: 'weekdays', days: [0] } },
    { name: 'Check investments', emoji: '📈', frequency: { type: 'weekdays', days: [1] } },
    { name: 'No food delivery', emoji: '🛵' },
  ],
  'Social': [
    { name: 'Call family', emoji: '📞', frequency: { type: 'timesPerWeek', count: 2 } },
    { name: 'Message a friend', emoji: '💬' },
    { name: 'Quality time with partner', emoji: '❤️' },
    { name: 'Compliment someone', emoji: '🌟' },
    { name: 'Meet a friend', emoji: '🤝', frequency: { type: 'timesPerWeek', count: 1 } },
    { name: 'Random act of kindness', emoji: '🎁', frequency: { type: 'timesPerWeek', count: 2 } },
  ],
  'Digital Wellbeing': [
    { name: 'Screen time under 3h', emoji: '📱' },
    { name: 'No social media', emoji: '🚫' },
    { name: 'No phone first hour', emoji: '🌄' },
    { name: 'Digital detox evening', emoji: '🔌', frequency: { type: 'timesPerWeek', count: 2 } },
    { name: 'No phone at meals', emoji: '🍽️' },
  ],
};

const EMOJI_CHOICES = [
  '✅', '💧', '🏋️', '🏃', '🧘', '📚', '💻', '🧠', '📝', '🍎',
  '😴', '🌅', '☕', '🎯', '🎸', '🗣️', '📞', '❤️', '💰', '🧹',
  '🚭', '📵', '🌳', '⚽', '🎨', '✍️', '🐕', '🌱', '🙏', '⭐',
];
