//! The styles a scene can be shown in: the same kitchen as a flat drawing, a
//! realistic picture or a painting in the manner of Studio Ghibli's films.
//! The things and their names are the same in every style; each style has its
//! own picture and its own regions over it.
//!
//! Adding one: a variant here, a field in `scene::Styles`, and an arm in each
//! match. A scene need not have every style; the switch shows those it has.
//! A style may be in beta, as a scene may: shown by `trunk serve`, not on
//! ruya.info (see [`show_beta`]).

use crate::lang::Lang;
use crate::scene::show_beta;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Style {
    Basic,
    Realistic,
    Ghibli,
}

impl Style {
    /// In the order the switch shows them.
    pub const ALL: [Style; 3] = [Style::Basic, Style::Realistic, Style::Ghibli];

    /// What a scene opens in when nothing was chosen; never one in beta.
    pub const DEFAULT: Style = Style::Ghibli;

    /// Still being made, and so not on ruya.info: the realistic pictures,
    /// for now.
    pub fn beta(self) -> bool {
        matches!(self, Style::Realistic)
    }

    /// Whether this build shows the style: every one, but for those in beta
    /// where those are not shown.
    pub fn shown(self) -> bool {
        self.shown_with(show_beta())
    }

    /// As [`Style::shown`], in a build that shows what is in beta or not.
    pub fn shown_with(self, beta: bool) -> bool {
        beta || !self.beta()
    }

    /// The `?s=` value.
    pub fn code(self) -> &'static str {
        match self {
            Style::Basic => "basic",
            Style::Realistic => "realistic",
            Style::Ghibli => "ghibli",
        }
    }

    /// The style a `?s=` value names, if this build shows it: one in beta,
    /// asked for on ruya.info, is ignored as an unknown one is.
    pub fn from_code(code: &str) -> Option<Style> {
        Style::ALL
            .into_iter()
            .filter(|s| s.shown())
            .find(|s| s.code() == code.trim())
    }

    /// The word for "style", the switch's accessible name.
    pub fn label(lang: Lang) -> &'static str {
        match lang {
            Lang::En => "Style",
            Lang::Ar => "النمط",
            Lang::De => "Stil",
            Lang::Sv => "Stil",
            Lang::Es => "Estilo",
            Lang::Uk => "Стиль",
            Lang::He => "סגנון",
            Lang::Ja => "スタイル",
            Lang::Pt => "Estilo",
        }
    }

    /// The switch shows a little picture of each style, which needs no words;
    /// this is what a screen reader says for it instead, and a mouse's tooltip.
    pub fn name(self, lang: Lang) -> &'static str {
        match (self, lang) {
            (Style::Basic, Lang::En) => "drawing",
            (Style::Basic, Lang::Ar) => "رسم",
            (Style::Basic, Lang::De) => "Zeichnung",
            (Style::Basic, Lang::Sv) => "teckning",
            (Style::Basic, Lang::Es) => "dibujo",
            (Style::Basic, Lang::Uk) => "малюнок",
            (Style::Basic, Lang::He) => "ציור",
            (Style::Basic, Lang::Ja) => "イラスト",
            (Style::Basic, Lang::Pt) => "desenho",
            (Style::Realistic, Lang::En) => "realistic",
            (Style::Realistic, Lang::Ar) => "واقعي",
            (Style::Realistic, Lang::De) => "realistisch",
            (Style::Realistic, Lang::Sv) => "realistisk",
            (Style::Realistic, Lang::Es) => "realista",
            (Style::Realistic, Lang::Uk) => "реалістичний",
            (Style::Realistic, Lang::He) => "מציאותי",
            (Style::Realistic, Lang::Ja) => "写実的",
            (Style::Realistic, Lang::Pt) => "realista",
            // the studio's name, as each language writes it
            (Style::Ghibli, Lang::En) => "Ghibli",
            (Style::Ghibli, Lang::Ar) => "جيبلي",
            (Style::Ghibli, Lang::De) => "Ghibli",
            (Style::Ghibli, Lang::Sv) => "Ghibli",
            (Style::Ghibli, Lang::Es) => "Ghibli",
            (Style::Ghibli, Lang::Uk) => "Гіблі",
            (Style::Ghibli, Lang::He) => "ג'יבלי",
            (Style::Ghibli, Lang::Ja) => "ジブリ",
            (Style::Ghibli, Lang::Pt) => "Ghibli",
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn codes_round_trip() {
        for s in Style::ALL {
            assert_eq!(Style::from_code(s.code()), Some(s));
        }
        assert_eq!(Style::from_code("photo"), None);
        assert!(Style::ALL.contains(&Style::DEFAULT));
    }

    #[test]
    fn ruya_opens_in_a_style_that_is_not_in_beta() {
        assert!(!Style::DEFAULT.beta());
        assert!(Style::DEFAULT.shown_with(false));
        assert!(Style::Realistic.shown_with(true));
        assert!(!Style::Realistic.shown_with(false));
    }

    #[test]
    fn every_style_has_a_name_in_every_language() {
        for s in Style::ALL {
            for l in Lang::ALL {
                assert!(!s.name(l).trim().is_empty());
            }
        }
    }
}
