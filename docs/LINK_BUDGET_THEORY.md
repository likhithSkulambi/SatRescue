# Link Budget Mathematical Theory & Reference Verification

## 1. Governing Equations (Consistent SI / Logarithmic Units)

1. **Satellite Slant Range ($d_{\text{km}}$):**
   $$d = \sqrt{(R + h)^2 - R^2 \cos^2(E)} - R \sin(E)$$
   where $R = 6371.0\text{ km}$, $h$ is satellite altitude (km), and $E$ is elevation angle converted to radians before trigonometric evaluation.

2. **Transmitter Power Conversion ($P_{\text{dBW}}$):**
   $$P(\text{dBW}) = 10 \log_{10}(P_{\text{watts}})$$

3. **Effective Isotropic Radiated Power ($\text{EIRP}$):**
   $$\text{EIRP} = P_{tx} + G_{tx} - L_{tx}\quad [\text{dBW}]$$

4. **Free Space Path Loss ($\text{FSPL}$, ITU-R P.525):**
   $$\text{FSPL} = 92.45 + 20 \log_{10}(f_{\text{GHz}}) + 20 \log_{10}(d_{\text{km}})\quad [\text{dB}]$$

5. **Total Propagation Loss ($L_{\text{prop}}$):**
   $$L_{\text{prop}} = \text{FSPL} + L_{\text{atm}} + L_{\text{rain}} + L_{\text{pol}} + L_{\text{shadow}}\quad [\text{dB}]$$

6. **Received Signal Power ($P_r$):**
   $$P_r = \text{EIRP} + G_{rx} - L_{\text{prop}} - L_{rx}\quad [\text{dBW}]$$

7. **Thermal Noise Power ($N$):**
   $$N = 10 \log_{10}(k \cdot T \cdot B)\quad [\text{dBW}]$$
   where $k = 1.380649 \times 10^{-23}\text{ J/K}$, $T$ is system noise temperature (K), and $B$ is receiver bandwidth (Hz).

8. **Signal-to-Noise Ratio ($\text{SNR}$):**
   $$\text{SNR} = P_r - N\quad [\text{dB}]$$

9. **Carrier-to-Noise Density Ratio ($C/N_0$):**
   $$C/N_0 = P_r - 10 \log_{10}(k \cdot T)\quad [\text{dB-Hz}]$$

10. **Energy Per Bit to Noise Density Ratio ($E_b/N_0$):**
    $$E_b/N_0 = C/N_0 - 10 \log_{10}(R_b)\quad [\text{dB}]$$

11. **Link Margin:**
    $$\text{Link Margin} = (E_b/N_0)_{\text{available}} - (E_b/N_0)_{\text{required}}\quad [\text{dB}]$$

12. **One-Way Propagation Delay:**
    $$\tau = \frac{d_{\text{km}} \times 1000}{299{,}792{,}458}\quad [\text{s}]$$

13. **Receiver Figure of Merit ($G/T$):**
    $$G/T = G_{rx} - 10 \log_{10}(T)\quad [\text{dB/K}]$$

## 2. Worked Reference Verification Checks

- **FSPL Check:** At $f = 1.6\text{ GHz}, d = 1000\text{ km}$:
  $$\text{FSPL} = 92.45 + 20\log_{10}(1.6) + 20\log_{10}(1000) = 92.45 + 4.0824 + 60.0 = 156.5324\text{ dB} \approx 156.53\text{ dB}$$
- **Delay Check:** At $d = 1000\text{ km}$:
  $$\tau = \frac{1{,}000{,}000}{299{,}792{,}458} = 0.00333564\text{ s} \approx 3.34\text{ ms}$$
- **Nadir Slant Range Check:** At $E = 90^\circ$, $\cos(90^\circ) = 0, \sin(90^\circ) = 1 \implies d = (R+h) - R = h$.
- **Bit Rate Scaling Check:** Doubling $R_b \to 2R_b$ adds $10\log_{10}(2) \approx 3.0103\text{ dB}$ to $10\log_{10}(R_b)$, reducing $E_b/N_0$ by $3.01\text{ dB}$.

## 3. References

1. **ITU-R Recommendation P.525-4**, *Calculation of free-space attenuation*, International Telecommunication Union, Geneva.
2. **Timothy Pratt & Jeremy E. Allnutt**, *Satellite Communications*, 3rd Edition, Wiley.
3. **Dennis Roddy**, *Satellite Communications*, 4th Edition, McGraw-Hill.
4. **Bruce R. Elbert**, *Introduction to Satellite Communication*, 3rd Edition, Artech House.
