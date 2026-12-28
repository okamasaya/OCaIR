use super::{distance, valid_ratio, Mask};
use std::collections::BTreeMap;

#[derive(Debug, PartialEq)]
pub enum Decision<'a> {
    Insufficient,
    Distance,
    Gap,
    Accept(&'a str),
}

pub struct Prediction<'a> {
    pub scores: Vec<(&'a str, f64)>,
    pub decision: Decision<'a>,
}

fn decide<'a>(scores: &[(&'a str, f64)]) -> Decision<'a> {
    if scores.len() < 2 {
        Decision::Insufficient
    } else if scores[0].1 > 0.14 {
        Decision::Distance
    } else if scores[1].1 - scores[0].1 < 0.035 {
        Decision::Gap
    } else {
        Decision::Accept(scores[0].0)
    }
}

/// Invalid ratios fail the entire comparison. No references is a valid abstention.
pub fn predict<'a>(
    query: &Mask,
    ratio: f64,
    samples: impl IntoIterator<Item = (&'a str, Mask, f64)>,
) -> Option<Prediction<'a>> {
    if !valid_ratio(ratio) {
        return None;
    }
    let mut minima = BTreeMap::new();
    for (label, mask, r) in samples {
        let d = distance(query, ratio, &mask, r)?;
        minima.entry(label).and_modify(|m: &mut f64| *m = m.min(d)).or_insert(d);
    }
    // Stable sort preserves Unicode label order from BTreeMap for ties.
    let mut scores: Vec<_> = minima.into_iter().collect();
    scores.sort_by(|a, b| a.1.total_cmp(&b.1));
    Some(Prediction { decision: decide(&scores), scores })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn boundaries() {
        assert_eq!(decide(&[("a", 0.14), ("b", 0.3)]), Decision::Accept("a"));
        assert_eq!(decide(&[("a", 0.), ("b", 0.035)]), Decision::Accept("a"));
        assert_eq!(decide(&[("a", 0.15), ("b", 0.15)]), Decision::Distance);
    }

    #[test]
    fn unicode_ties_and_invalid_samples() {
        let m = [0; 80];
        let p = predict(&m, 1., [("𠮷", m, 1.), ("山", m, 1.)]).unwrap();
        assert_eq!(p.scores[0].0, "山");
        assert_eq!(p.decision, Decision::Gap);
        assert!(predict(&m, 1., [("山", m, f64::NAN)]).is_none());
        assert!(predict(&m, 0., []).is_none());
    }
}
