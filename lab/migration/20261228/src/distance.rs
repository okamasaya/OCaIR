//! Phase 1: Desktop 0.1 engine.rank のうち、1文字と1見本の距離だけ。
pub const PIXELS: usize = 20 * 32;
pub type Mask = [u8; PIXELS / 8];

/// 行優先、各バイトの最上位ビットから順に格納する。
/// 受入可能な縦横比は Python 版の見本検査に合わせる。
pub fn distance(a: &Mask, ratio_a: f64, b: &Mask, ratio_b: f64) -> Option<f64> {
    for ratio in [ratio_a, ratio_b] {
        if !valid_ratio(ratio) {
            return None;
        }
    }
    // XOR の 1 が異なる画素。Python と同じ順序で倍精度演算する。
    let different: u32 = a.iter().zip(b).map(|(x, y)| (x ^ y).count_ones()).sum();
    Some(different as f64 / PIXELS as f64 + 0.35 * (ratio_a - ratio_b).abs())
}

#[cfg(test)]
mod tests {
    use super::*;
    const ZERO: Mask = [0; 80];

    #[test]
    fn endpoints() {
        assert_eq!(distance(&ZERO, 1., &ZERO, 1.), Some(0.0));
        assert_eq!(distance(&ZERO, 1., &[255; 80], 1.), Some(1.0));
    }

    #[test]
    fn single_pixel() {
        for bit in 0..PIXELS {
            let mut m = ZERO;
            m[bit / 8] = 128 >> (bit % 8);
            assert_eq!(distance(&m, 1., &ZERO, 1.), Some(1.0 / 640.0));
        }
    }

    #[test]
    fn exact_boundaries() {
        let mut m = ZERO;
        m[0] = 0xc0;
        assert_eq!(distance(&ZERO, 0.125, &m, 0.21607142857142858), Some(0.035));
        m[0] = 0xe0;
        assert_eq!(distance(&ZERO, 0.125, &m, 0.5116071428571429), Some(0.14));
    }

    #[test]
    fn invalid_ratio() {
        for r in [0., -1., f64::NAN, f64::INFINITY, 100_000.] {
            assert_eq!(distance(&ZERO, r, &ZERO, 1.), None);
            assert_eq!(distance(&ZERO, 1., &ZERO, r), None);
        }
    }
}

fn valid_ratio(ratio: f64) -> bool { ratio > 0.0 && ratio < 100_000.0 }
#[path = "ranking.rs"]
mod ranking;
pub use ranking::*;
