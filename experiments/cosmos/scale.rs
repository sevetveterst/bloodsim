// Fixed 256^3 TreePM comparison for the BloodSim scaling experiment.
use std::{fs, thread, time::Instant};
const N: usize = 256;
const V: usize = N * N * N;
const H: f64 = 50. / 256.;
const RS: f64 = 1.25 * H;
const DU: f64 = 0.5 * 4.5 * 1.0001 / 4096.;
type P = [f64; 3];
type C = [f64; 2];
fn add(a: P, b: P) -> P {
    [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
}
fn times(p: P, k: f64) -> P {
    p.map(|x| x * k)
}
fn diff(a: P, b: P) -> P {
    add(a, times(b, -1.)).map(|d| d - 50. * (d / 50. + 0.5).floor())
}
fn norm(d: P) -> f64 {
    d[0] * d[0] + d[1] * d[1] + d[2] * d[2]
}
fn par<T: Send>(a: &mut [T], chunk: usize, f: impl Fn(usize, &mut [T]) + Sync) {
    let block = a.len().div_ceil(chunk * 18) * chunk;
    thread::scope(|s| {
        for (i, part) in a.chunks_mut(block).enumerate() {
            let f = &f;
            s.spawn(move || f(i * block, part));
        }
    });
}
fn lines(a: &mut [C], st: usize, width: usize, w: &[C]) {
    for i in 1..N {
        let j = (i as u8).reverse_bits() as usize;
        if i < j {
            for b in 0..width {
                a.swap(i * st + b, j * st + b)
            }
        }
    }
    let mut h = 1;
    while h < N {
        let step = N / (2 * h);
        for group in 0..step {
            for k in 0..h {
                let base = (group * 2 * h + k) * st;
                let [r, t] = w[k * step];
                for b in 0..width {
                    let i = base + b;
                    let [x, y] = a[i];
                    let [u, v] = a[i + h * st];
                    let p = u * r - v * t;
                    let q = u * t + v * r;
                    a[i + h * st] = [x - p, y - q];
                    a[i] = [x + p, y + q];
                }
            }
        }
        h *= 2;
    }
}
fn fft(a: &mut [C], w: &[C]) {
    par(a, N * N, |_, s| {
        for slab in s.chunks_mut(N * N) {
            for row in slab.chunks_mut(N) {
                lines(row, 1, 1, w)
            }
            lines(slab, N, N, w)
        }
    });
    lines(a, N * N, N * N, w)
}
fn corners(p: P) -> [(usize, P); 8] {
    let mut b = [0; 3];
    let mut v = [0.; 3];
    for j in 0..3 {
        let f = p[j] / H - 0.5;
        b[j] = (f.floor() + 256.) as usize % N;
        v[j] = 1. - (f - f.floor());
    }
    std::array::from_fn(|k| {
        let mut id = 0;
        let mut w = v;
        for d in 0..3 {
            let bit = (k >> d) & 1;
            id += ((b[d] + bit) % N) << (8 * d);
            if bit == 1 {
                w[d] = 1. - v[d]
            }
        }
        (id, w)
    })
}
struct Coeff {
    w: Vec<C>,
    inv: Vec<C>,
    step: Vec<[f64; 4]>,
    tab: Vec<f64>,
    green: Vec<f64>,
}
fn field(x: &[P], m: f64, c: &Coeff) -> Vec<P> {
    let mut a = vec![[0.; 2]; V];
    for &p in x {
        for (j, [u, v, w]) in corners(p) {
            a[j][0] += m / (H * H * H) * u * v * w
        }
    }
    fft(&mut a, &c.w);
    for (z, k) in a.iter_mut().zip(&c.green) {
        z[0] *= k;
        z[1] *= k
    }
    let mut g = vec![[0.; 3]; V];
    for d in 0..3 {
        let mut t: Vec<C> = a
            .iter()
            .enumerate()
            .map(|(i, &[r, s])| {
                let j = ((i >> (8 * d)) & 255) as i32;
                let k = std::f64::consts::TAU / 50.
                    * (if j == 128 {
                        0
                    } else if j < 128 {
                        j
                    } else {
                        j - 256
                    }) as f64;
                [0. * r - k * s, 0. * s + k * r]
            })
            .collect();
        fft(&mut t, &c.inv);
        for (p, z) in g.iter_mut().zip(t) {
            p[d] = z[0] / V as f64
        }
    }
    x.iter()
        .map(|&p| {
            let mut v = [0.; 3];
            for (j, [a, b, c]) in corners(p) {
                v = add(v, times(g[j], -(a * b * c)))
            }
            v
        })
        .collect()
}
struct Node {
    c: P,
    h: f64,
    m: f64,
    mean: P,
    lo: usize,
    hi: usize,
    next: usize,
}
struct Tree {
    nodes: Vec<Node>,
    ids: Vec<usize>,
    scratch: Vec<usize>,
}
fn oct(p: P, c: P) -> usize {
    (p[0] >= c[0]) as usize + 2 * (p[1] >= c[1]) as usize + 4 * (p[2] >= c[2]) as usize
}
impl Tree {
    fn build(&mut self, x: &[P], mass: f64, c: P, h: f64, lo: usize, hi: usize, depth: usize) {
        let id = self.nodes.len();
        let mut cnt = [0; 8];
        let mut m = 0.;
        let mut sum = [0.; 3];
        for &j in &self.ids[lo..hi] {
            m += mass;
            sum = add(sum, times(add(x[j], times(c, -1.)), mass));
            cnt[oct(x[j], c)] += 1
        }
        self.nodes.push(Node {
            c,
            h,
            m,
            mean: add(c, times(sum, 1. / m)),
            lo,
            hi,
            next: id + 1,
        });
        if hi - lo <= 8 || depth > 40 {
            return;
        }
        let mut pos = lo;
        for n in &mut cnt {
            let v = *n;
            *n = pos;
            pos += v
        }
        for &j in &self.ids[lo..hi] {
            let q = oct(x[j], c);
            self.scratch[cnt[q]] = j;
            cnt[q] += 1
        }
        self.ids[lo..hi].copy_from_slice(&self.scratch[lo..hi]);
        pos = lo;
        for (q, end) in cnt.into_iter().enumerate() {
            if end > pos {
                let child = std::array::from_fn(|d| c[d] + ((q >> d) & 1) as f64 * h - 0.5 * h);
                self.build(x, mass, child, h * 0.5, pos, end, depth + 1);
                pos = end
            }
        }
        self.nodes[id].next = self.nodes.len()
    }
    fn walk(&self, x: &[P], i: usize, m: f64, soft: f64, tab: &[f64]) -> P {
        let force = |r2: f64| {
            let r = r2.sqrt();
            let t = r / (2. * RS) / DU;
            let k = t as usize;
            let gu = tab[k] + (t - k as f64) * (tab[k + 1] - tab[k]);
            let q = r2 + soft * soft;
            1. / (q * q.sqrt()) - (1. - gu) / (r2 * r)
        };
        let cut = (4.5 * RS) * (4.5 * RS);
        let p = x[i];
        let mut k = 0;
        let mut a = [0.; 3];
        while k < self.nodes.len() {
            let b = &self.nodes[k];
            let near = norm(diff(p, b.c).map(|d| (d.abs() - b.h).max(0.)));
            if near >= cut {
                k = b.next;
                continue;
            }
            if b.next == k + 1 {
                for &v in &self.ids[b.lo..b.hi] {
                    if v == i {
                        continue;
                    }
                    let d = diff(p, x[v]);
                    let r2 = norm(d);
                    if r2 < cut && r2 > 0. {
                        a = add(a, times(d, -force(r2) * m))
                    }
                }
            } else {
                let d = diff(p, b.mean);
                let r2 = norm(d);
                if near > 0. && 4. * b.h * b.h < 0.25 * r2 {
                    if r2 < cut {
                        a = add(a, times(d, -force(r2) * b.m))
                    }
                    k = b.next;
                    continue;
                }
            }
            k += 1
        }
        a
    }
}
fn accel(x: &[P], epoch: f64, c: &Coeff) -> Vec<P> {
    let m = 3. * 0.315 / (8. * std::f64::consts::PI) * 50. * 50. * 50. / x.len() as f64;
    let mut g = field(x, m, c);
    let mut tree = Tree {
        nodes: vec![],
        ids: (0..x.len()).collect(),
        scratch: vec![0; x.len()],
    };
    tree.build(x, m, [25.; 3], 25., 0, x.len(), 0);
    let eps = 0.05 * 50. / 128.;
    let soft = if epoch <= 0.25 {
        eps
    } else {
        eps * 0.25 / epoch
    };
    par(&mut g, 512, |offset, s| {
        for (i, p) in s.iter_mut().enumerate() {
            *p = add(*p, tree.walk(x, i + offset, m, soft, &c.tab))
        }
    });
    g
}
fn sector(p: P) -> usize {
    let [x, y, z] = p.map(|v| ((v / 50. * 4.) as usize).min(3));
    x + 4 * y + 16 * z
}
fn frame(dir: &str, i: usize, a: f64, x: &[P], q: u64) {
    let mut img = vec![0f32; 160000];
    for &p in x {
        let d = diff(p, [25.; 3]);
        if d.iter().all(|v| v.abs() < 25.) {
            let [u, v, _] = d.map(|r| (((r + 25.) / 50. * 400.) as usize).min(399));
            img[u + 400 * v] += q as f32
        }
    }
    let mut b = Vec::with_capacity(640008);
    b.extend((a as f32).to_le_bytes());
    b.extend(400_u32.to_le_bytes());
    for t in img {
        b.extend(t.to_le_bytes())
    }
    fs::write(format!("{dir}/M_{i:03}.bin"), b).unwrap()
}
fn load<const K: usize>(path: &str) -> Vec<[f64; K]> {
    let b = fs::read(path).unwrap();
    assert_eq!(b.len() % (8 * K), 0);
    b.chunks_exact(8 * K)
        .map(|row| {
            std::array::from_fn(|j| f64::from_le_bytes(row[8 * j..8 * j + 8].try_into().unwrap()))
        })
        .collect()
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let mut x = load::<3>(&args[1]);
    let mut p = x.split_off(x.len() / 2);
    assert!(matches!(x.len(), 1000000 | 4000000) && x.len() == p.len());
    let mut values = load::<1>(&args[2]).into_iter().flatten();
    let w: Vec<C> = (0..128)
        .map(|_| std::array::from_fn(|_| values.next().unwrap()))
        .collect();
    let inv = w.iter().map(|&[a, b]| [a, -b]).collect();
    let step = (0..64)
        .map(|_| std::array::from_fn(|_| values.next().unwrap()))
        .collect();
    let tab = values.by_ref().take(4098).collect();
    let c = Coeff {
        w,
        inv,
        step,
        tab,
        green: values.collect(),
    };
    assert_eq!(c.green.len(), V);
    let dir = &args[3];
    fs::create_dir(dir).unwrap();
    let start = Instant::now();
    let q = 64000000 / x.len() as u64;
    let mut ids = Vec::with_capacity(x.len());
    let mut totals = [0u64; 64];
    for &v in &x {
        let id = sector(v);
        ids.push(id);
        totals[id] += q
    }
    frame(dir, 0, 0.02, &x, q);
    let mut g = accel(&x, 0.02, &c);
    for (i, &[k1, dr, k2, a]) in c.step.iter().enumerate() {
        for j in 0..x.len() {
            p[j] = add(p[j], times(g[j], k1));
            x[j] = add(x[j], times(p[j], dr)).map(|d| d - 50. * (d / 50.).floor())
        }
        g = accel(&x, a, &c);
        for j in 0..x.len() {
            p[j] = add(p[j], times(g[j], k2))
        }
        let mut actual = [0u64; 64];
        for (id, &v) in ids.iter_mut().zip(&x) {
            let next = sector(v);
            if next != *id {
                totals[*id] -= q;
                totals[next] += q;
                *id = next
            }
            actual[next] += q
        }
        assert_eq!(actual, totals);
        assert_eq!(actual.iter().sum::<u64>(), 64000000);
        if (i + 1) % 8 == 0 {
            frame(dir, (i + 1) / 8, a, &x, q);
            println!("step {}", i + 1)
        }
    }
    println!("L1=true evolve_ns={}", start.elapsed().as_nanos());
}
