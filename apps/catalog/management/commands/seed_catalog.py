from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Course, Lesson

DURATIONS = [16, 18, 15, 19, 17, 20, 15, 18, 16, 19, 17, 15, 20, 18, 16]

COURSES_DATA = [
    {
        'slug': 'start',
        'name': 'Getting Started',
        'level': Course.LEVEL_BEGINNER,
        'lessons': [
            'How to Start Trading in 2026',
            'Basic Trading Terminology',
            'How to Read Charts Like a Pro Trader',
            'How to Grow a Small Account',
            'How Much Leverage Is Right?',
            'Trade Execution Mechanics',
            'Trading Capitalisation',
            'Choosing a Broker',
            'Opening and Using a Demo Account',
            '5 Trading Mistakes Everyone Makes',
        ],
    },
    {
        'slug': 'indicators',
        'name': 'Indicators and Strategies',
        'level': Course.LEVEL_INTERMEDIATE,
        'lessons': [
            'Candlestick Basics',
            'Moving Averages Explained',
            '50 EMA and 20 EMA Strategy',
            'How to Use the RSI Indicator',
            'MACD in Practice',
            'Supertrend for Continuation Trading',
            'How to Use Fibonacci',
            'FRVP Trading Strategy',
            "Yesterday's VWAP",
            'N Patterns with VWAP',
            '1-Minute Scalping Using Bollinger Bands',
            'The Power of Morning and Evening Star Patterns',
            '1-Hour Support and Resistance',
            'Session-Based Trading',
        ],
    },
    {
        'slug': 'smc',
        'name': 'Smart Money and Liquidity',
        'level': Course.LEVEL_ADVANCED,
        'lessons': [
            'Smart Money Concepts (SMC)',
            'Market Structure: BOS and CHoCH',
            'What Is Liquidity?',
            'Liquidity Sweeps and Stop Hunts',
            'PDH/PDL Liquidity',
            'What Is a Fair Value Gap (FVG)?',
            'Inverted FVG After a False Breakout',
            'The Perfect Order Block',
            'Premium and Discount Zones',
            'Order Flow and Delta Value',
            'Forex Trap Trading Strategies',
            '4 Trading Secrets Hidden from You',
        ],
    },
    {
        'slug': 'risk',
        'name': 'Risk and Money Management',
        'level': Course.LEVEL_BEGINNER,
        'lessons': [
            'Why Risk Comes Before Profit',
            'Risking a Fixed Percent per Trade',
            'Stop-Loss Placement',
            'Position Sizing Step by Step',
            'Mathematics of Risk-Reward Ratio',
            'Daily and Weekly Loss Limits',
            'Dangers of Overleveraging',
            'Handling Market Volatility',
            'Drawdowns and Recovery Math',
            'Diversification and Correlation',
            'The Loss Recovery Plan',
            'How to Recover from Trading Losses',
        ],
    },
    {
        'slug': 'psychology',
        'name': 'Trading Psychology',
        'level': Course.LEVEL_ALL,
        'lessons': [
            'Fear, Greed and FOMO',
            'The Psychology of Losses',
            'Revenge Trading and How to Stop It',
            'Handling a Losing Streak',
            'Conquering Post-Win Overconfidence',
            'Building Trading Discipline',
            'Patience and Trade Selection',
            'Behavioural Economics',
            'Trading in the Zone',
            'The Mental Game of Trading',
            'Meditation for Traders',
            'Pre-Market Routine',
            'Avoiding Burnout and Resting Well',
            'Market Wizards',
        ],
    },
    {
        'slug': 'planning',
        'name': 'Plan, Journal and Review',
        'level': Course.LEVEL_ALL,
        'lessons': [
            'How to Create a Trading Plan',
            'Building Your Trading Edge',
            'How to Maintain a Trading Journal',
            'Building a Trading Journal',
            'Weekly Performance Review',
            'Backtesting Your Strategy',
            'From Paper Trading to Live Trading',
            'Economic Calendar and News',
            'Interest Rates and Currencies',
            'Fundamentals: Understanding the Why',
        ],
    },
    {
        'slug': 'markets',
        'name': 'Markets and Instruments',
        'level': Course.LEVEL_BEGINNER,
        'lessons': [
            'How the Forex Market Works',
            'Majors, Minors and Exotics',
            'Pips, Lots and Pip Value',
            'Trading Sessions and Liquidity Hours',
            'Reading a Forex Trade Ticket',
            'Gold (XAUUSD) Trading Basics',
            'Indices Trading Basics',
            'Crypto Trading Basics',
            'CFDs Explained',
            'Futures Contracts Basics',
            'What Is an Option?',
            'Calls and Puts Explained',
        ],
    },
]


class Command(BaseCommand):
    help = 'Seed TheFinSkool catalog with 7 courses and 84 pre-recorded trading lessons.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Overwrite existing seeded course/lesson titles and durations with defaults.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        reset = options['reset']
        created_courses = 0
        created_lessons = 0

        for ci, course_data in enumerate(COURSES_DATA):
            defaults = {
                'name': course_data['name'],
                'level': course_data['level'],
                'sort_order': ci + 1,
                'is_published': True,
            }
            if reset:
                course, c_created = Course.objects.update_or_create(
                    slug=course_data['slug'], defaults=defaults
                )
            else:
                course, c_created = Course.objects.get_or_create(
                    slug=course_data['slug'], defaults=defaults
                )
            if c_created:
                created_courses += 1

            for i, title in enumerate(course_data['lessons']):
                lesson_num = i + 1
                lesson_slug = f"{course_data['slug']}-{lesson_num}"
                mins = DURATIONS[(ci * 3 + i * 2) % len(DURATIONS)]
                seed = ci * 100 + lesson_num
                kind = (ci * 3 + lesson_num) % 9

                lesson_defaults = {
                    'course': course,
                    'lesson_number': lesson_num,
                    'title': title,
                    'duration_minutes': mins,
                    'price_usd': Decimal('1.00'),
                    'chart_seed': seed,
                    'chart_kind': kind,
                    'is_published': True,
                }
                if reset:
                    _, l_created = Lesson.objects.update_or_create(
                        slug=lesson_slug, defaults=lesson_defaults
                    )
                else:
                    _, l_created = Lesson.objects.get_or_create(
                        slug=lesson_slug, defaults=lesson_defaults
                    )
                if l_created:
                    created_lessons += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Catalog ready: {Course.objects.count()} courses, {Lesson.objects.count()} lessons '
                f'(newly created: {created_courses} courses, {created_lessons} lessons).'
            )
        )
