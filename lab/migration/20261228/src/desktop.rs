mod distance;
use distance::{predict, Decision, Mask};
use std::{slice, str};

fn sample(bytes: &[u8]) -> (Mask, f64) {
    (bytes[..80].try_into().unwrap(), f64::from_le_bytes(bytes[80..].try_into().unwrap()))
}

/// Caller owns disjoint buffers, valid for the duration of this call.
/// Requests contain nq samples then nr ASCII-labelled samples. Return bytes written.
#[no_mangle]
pub unsafe extern "C" fn digloq_v1(
    input: *const u8, nq: usize, nr: usize, out: *mut u8, capacity: usize
) -> usize {
    if nq == 0 || nq > 62 || nr > 496 || input.is_null() || out.is_null()
        || capacity > nq * (1 + 62 * 9) { return 0; }
    std::panic::catch_unwind(|| {
        let bytes = slice::from_raw_parts(input, nq * 88 + nr * 89);
        let (queries, data) = bytes.split_at(nq * 88);
        let mut refs = Vec::with_capacity(nr);
        for row in data.chunks_exact(89) {
            if !row[0].is_ascii_alphanumeric() { return 0; }
            let (mask, ratio) = sample(&row[1..]);
            refs.push((str::from_utf8(&row[..1]).unwrap(), mask, ratio));
        }
        let mut result = Vec::with_capacity(capacity);
        for query in queries.chunks_exact(88) {
            let (mask, ratio) = sample(query);
            let Some(p) = predict(&mask, ratio, refs.iter().copied()) else { return 0 };
            result.push(match p.decision {
                Decision::Accept(label) => label.as_bytes()[0],
                _ => b'?',
            });
            for (label, score) in p.scores {
                result.push(label.as_bytes()[0]);
                result.extend(score.to_le_bytes());
            }
        }
        if result.len() != capacity { return 0; }
        std::ptr::copy_nonoverlapping(result.as_ptr(), out, capacity);
        capacity
    }).unwrap_or(0)
}
