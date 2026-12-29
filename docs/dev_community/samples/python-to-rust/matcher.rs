use std::slice;

const BYTES: usize = 80; // 20 x 32 pixels = 640 bits

fn distance(a: &[u8], ra: f64, b: &[u8], rb: f64) -> f64 {
    let h: u32 = a.iter().zip(b).map(|(x, y)| (x ^ y).count_ones()).sum();
    h as f64 / 640.0 + 0.35 * (ra - rb).abs()
}

/// Returns the accepted template index (>= 0), or why it was held:
/// -1 = too few templates, -2 = too far, -3 = runner-up too close, -9 = invalid input
#[no_mangle]
pub unsafe extern "C" fn judge(
    q: *const u8, rq: f64, refs: *const u8, ratios: *const f64, n: usize, out: *mut f64,
) -> i32 {
    if q.is_null() || refs.is_null() || ratios.is_null() || out.is_null() || n > 62 {
        return -9;
    }
    let q = slice::from_raw_parts(q, BYTES);
    let refs = slice::from_raw_parts(refs, BYTES * n);
    let ratios = slice::from_raw_parts(ratios, n);
    let out = slice::from_raw_parts_mut(out, n);
    let valid = |r: f64| r > 0.0 && r < 100_000.0; // NaN fails here too
    if !valid(rq) || !ratios.iter().all(|&r| valid(r)) {
        return -9;
    }
    for i in 0..n {
        out[i] = distance(q, rq, &refs[i * BYTES..(i + 1) * BYTES], ratios[i]);
    }
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by(|&i, &j| out[i].total_cmp(&out[j])); // stable sort: ties keep index order
    if n < 2 {
        -1
    } else if out[order[0]] > 0.14 {
        -2
    } else if out[order[1]] - out[order[0]] < 0.035 {
        -3
    } else {
        order[0] as i32
    }
}
