import http from 'k6/http';
import { check } from 'k6';

export const options = {
  scenarios: { browse: { executor: 'per-vu-iterations', vus: 8, iterations: 3000, maxDuration: '2m' } },
  summaryTrendStats: ['avg','med','p(95)','p(99)','max'],
  thresholds: { checks: ['rate==1'], http_req_failed: ['rate==0'] }
};
const base = 'http://127.0.0.1:8095';
const routes = [
  '/listings?city=Pune&kind=rent', '/listings/1', '/overview',
  '/listings?city=Mumbai&kind=resale', '/listings/7',
  '/listings?city=Bengaluru&kind=rent', '/listings/3', '/overview',
  '/listings?city=Hyderabad&kind=rent', '/listings?city=Ahmedabad&kind=resale'
];
export default function () {
  const path = routes[(__ITER + __VU) % routes.length];
  const res = http.get(base + path);
  check(res, {
    'correct response and cache mode': r => {
      if (r.status !== 200) return false;
      const mode = r.headers['X-Cache'];
      if (__ENV.MODE === 'before' ? mode !== 'BYPASS' : !['HIT','MISS'].includes(mode)) return false;
      const body = r.json();
      if (path === '/overview') return body.length === 10;
      if (path.includes('?')) return body.length === 20 && path.includes('city=' + body[0].city) && path.includes('kind=' + body[0].kind);
      return body.id === Number(path.split('/').pop());
    }
  });
}
export function handleSummary(data) {
  const m = data.metrics;
  const result = { mode: __ENV.MODE, requests:m.http_reqs.values.count, rps:m.http_reqs.values.rate,
                   failures:m.http_req_failed.values.passes, checks:m.checks.values.rate,
                   duration_ms:m.http_req_duration.values };
  return {stdout: 'K6_RESULT ' + JSON.stringify(result) + '\n'};
}
