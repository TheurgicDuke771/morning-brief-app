// Generated from spec/constants.yaml by `mb codegen`. Do not edit.

package app.morningbrief.core.generated

public object SpecConstants {
    public object Issue {
        public val readingMinutes: Int = 20
        public val wordsPerMinute: Int = 230
        public val fullArticles: Int = 4
        public val longWords: Int = 2300
        public val openingWords: Int = 450
        public val maxWords: Int = 1800
        public val savedDays: Int = 10
        public val imagesPerArticle: Int = 1
        public val editionBoundary: String = "04:00"
    }

    public object Reading {
        public val articleFontOptions: List<String> = listOf("paper", "system")
        public val articleFontDefault: String = "paper"
    }

    public object Retention {
        public val optionsDays: List<Int?> = listOf(7, 30, 90, null)
        public val defaultDays: Int = 30
    }

    public object Dedup {
        public val sameStoryWindowHours: Int = 36
    }

    public object Random {
        public val algorithm: String = "splitmix64"
        public val seed: String = "issue_date_yyyymmdd"
    }

    public val sortTieBreak: List<String> = listOf("score_desc", "published_desc", "id_asc")
    public val topics: List<String> = listOf("world", "regional", "politics", "business", "tech", "science", "health", "culture", "sport")
    public val neverShowWords: List<String> = listOf("coupon", "coupons", "promo code", "promo codes", "sponsored", "horoscope", "horoscopes", "discount", "discounts", "lowest price", "gift guide", "gift guides", "giveaway", "giveaways")
    public val adPatterns: List<String> = listOf("\\b(best|top|hottest|today['’]s|daily|weekend|black friday|cyber monday|prime day) ((?!trade|peace|arms|climate|tax)[a-z0-9-]+ )?deals\\b", "\\bdeals? of the (day|week|month)\\b", "[0-9] ?(%|percent|per cent) off\\b(?! [a-z]+ (peak|high|highs|record)\\b)", "[\$£€₹] ?[0-9][0-9.,]* off\\b", "(^|[:|] )save (up to )?[\$£€₹] ?[0-9]", "(^|[:|] )save (up to )?[0-9]+ ?%", "\\b(for|now) (just|only) [\$£€₹] ?[0-9]")
}
