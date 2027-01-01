//! Validate a borrowed buffer of 90-byte records without allocating.
const SIZE: usize = 90;

/// # Safety
/// For a valid length, ptr must point to len readable, immutable bytes for this call.
#[no_mangle]
pub unsafe extern "C" fn check_samples(ptr: *const u8, len: usize) -> usize {
    if ptr.is_null() || len == 0 || len > 496 * SIZE || len % SIZE != 0 {
        return 0;
    }
    let data = unsafe { std::slice::from_raw_parts(ptr, len) };
    let mut seen = [false; 128];
    let mut last = 0;
    let mut first = 0;
    for (i, row) in data.chunks_exact(SIZE).enumerate() {
        let label = row[0];
        let ratio = f64::from_be_bytes(row[2..10].try_into().unwrap());
        if !label.is_ascii_alphanumeric() || !(0.0 < ratio && ratio < 100000.0)
            || row[1] > 1 || (row[1] == 1 && ratio.fract() != 0.0)
        {
            return 0;
        }
        if label != last {
            if seen[label as usize] {
                return 0;
            }
            seen[label as usize] = true;
            last = label;
            first = i;
        }
        if i - first >= 8 || data[first*SIZE..i*SIZE].chunks_exact(SIZE)
            .any(|prev| prev[2..] == row[2..])
        {
            return 0;
        }
    }
    len / SIZE
}
