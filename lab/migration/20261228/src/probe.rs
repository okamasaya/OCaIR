// テスト専用。16進のビット表現を使い、文字列への丸めを避ける。
mod distance;
use distance::{distance, Mask};
use std::io::{self, BufRead};

fn mask(s: &str) -> Option<Mask> {
    let mut out = [0; 80];
    if !s.is_ascii() || s.len() != out.len() * 2 {
        return None;
    }
    for (i, byte) in out.iter_mut().enumerate() {
        *byte = u8::from_str_radix(&s[i*2..i*2+2], 16).ok()?;
    }
    Some(out)
}

fn ratio(s: &str) -> Option<f64> {
    Some(f64::from_bits(u64::from_str_radix(s, 16).ok()?))
}

fn score(line: &str) -> Option<f64> {
    let mut it = line.split_whitespace();
    let d = distance(&mask(it.next()?)?, ratio(it.next()?)?,
                     &mask(it.next()?)?, ratio(it.next()?)?)?;
    if it.next().is_some() { None } else { Some(d) }
}

fn main() -> io::Result<()> {
    for line in io::stdin().lock().lines() {
        let line = line?;
        if let Some(input) = line.strip_prefix("rank ") {
            println!("{}", classify(input).ok_or(io::ErrorKind::InvalidInput)?);
            continue;
        }
        match score(&line) {
            Some(x) => println!("{:016x}", x.to_bits()),
            None => return Err(io::ErrorKind::InvalidInput.into()),
        }
    }
    Ok(())
}

fn classify(line: &str) -> Option<String> {
    use distance::Decision::*;
    let mut it = line.split_whitespace();
    let q = mask(it.next()?)?;
    let r = ratio(it.next()?)?;
    let mut refs = Vec::new();
    while let Some(label) = it.next() {
        refs.push((label, mask(it.next()?)?, ratio(it.next()?)?));
    }
    let p = distance::predict(&q, r, refs)?;
    let (label, reason) = match p.decision {
        Insufficient => ("?", "insufficient"),
        Distance => ("?", "distance"),
        Gap => ("?", "gap"),
        Accept(label) => (label, "accept"),
    };
    let mut result = format!("{label} {reason}");
    for (key, d) in p.scores {
        result.push_str(&format!(" {key} {:016x}", d.to_bits()));
    }
    Some(result)
}
