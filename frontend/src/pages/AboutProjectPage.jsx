import { BookOpen, ExternalLink, Info, ShieldAlert } from "lucide-react";

export function AboutProjectPage() {
  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-xl font-bold flex items-center gap-2">
          <Info className="w-5 h-5 text-cyan-400" /> About SatRescue – Satellite-Phone Emergency Network
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Activity Based Learning (ABL) Micro-Project — Subject: Satellite System Design
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-3 text-xs leading-relaxed">
        <h2 className="text-sm font-semibold text-cyan-400">Primary Engineering Objectives</h2>
        <p>
          1. <strong>Mathematical Link Budget Design & Evaluation:</strong> Computes satellite slant range, EIRP, ITU-R P.525 free space path loss, total environmental attenuation, received power, thermal noise, SNR, C/N0, Eb/N0, G/T, link margin, sensitivity margin, and one-way propagation delay independently across uplink, downlink, and gateway feeder hops.
        </p>
        <p>
          2. <strong>Subscriber Location Database & Disaster Response Coordination:</strong> Manages subscriber coordinates, location freshness states, historical GPS logs, emergency SOS transmission with store-and-forward queuing, rule-based P1–P4 prioritization, and Haversine rescue unit recommendation across Karnataka demonstration locations (Bengaluru, Tumakuru, Chikkaballapur, Kodagu, Udupi, Uttara Kannada).
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-2 text-xs">
          <h2 className="text-sm font-semibold flex items-center gap-1.5 text-cyan-400">
            <BookOpen className="w-4 h-4" /> Engineering References
          </h2>
          <ul className="space-y-1.5 text-slate-600 dark:text-slate-300 list-disc list-inside">
            <li>ITU-R Recommendation P.525-4: Calculation of free-space attenuation.</li>
            <li>Timothy Pratt, Jeremy Allnutt — <em>Satellite Communications</em> (Link Budget & Earth Geometry).</li>
            <li>Dennis Roddy — <em>Satellite Communications</em> (System Noise Temp, G/T & Carrier-to-Noise Density).</li>
            <li>Bruce Elbert — <em>Introduction to Satellite Communication</em> (LEO/MEO/GEO MSS architectures).</li>
          </ul>
          <div className="pt-2">
            <a
              href="http://127.0.0.1:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-cyan-400 hover:underline font-medium"
            >
              Open FastAPI Swagger Documentation <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>

        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-5 space-y-2 text-xs">
          <h2 className="text-sm font-semibold flex items-center gap-1.5 text-rose-400">
            <ShieldAlert className="w-4 h-4" /> Simulation Limitations & Disclaimers
          </h2>
          <ul className="space-y-1.5 text-slate-700 dark:text-slate-200 list-disc list-inside">
            <li>Academic simulation prototype — NOT operational disaster-response infrastructure; transmits no real SOS alerts.</li>
            <li>All subscriber names, phone identifiers (<code>SATSIM-*</code>), and coordinates are fictional demonstration records.</li>
            <li>Orbital motion uses a simplified circular Keplerian ground-track model rather than SGP4/SDP4 TLE propagation.</li>
            <li>Packet error probabilities use an educational BPSK/QPSK AWGN approximation rather than a certified modem specification.</li>
            <li>Rescue team distances use straight-line Haversine geodesics, not navigable road routes.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
