// ---------------- declarations ----------------
record Patient { int id; int age; float weight; int bed; };
Patient p;
int hr[8]; // ring buffer: last 8 HR samples (bpm)
int head; // index of the OLDEST sample in hr
int sbp, dbp; // mmHg; sbp = 0 means cuff disconnected
float temp, spo2;
float avgHr, shock, map;
int i, sum, valid, level;
float ecg[3][250]; // 3 ECG leads x 250 samples

proc float average(int a[8], int k);
proc int oncall(int bed);
proc notify(int station, int lvl);
proc page(int doctor, int lvl);
proc float read(int sensor); // removes next sample from the sensor FIFO

// ---------------- rule body -------------------
level = 0; sum = 0; valid = 0; i = 0;
while (i < 8) {
  if (hr[(head + i) % 8] < 0) break; // lead-off: stop scanning
  sum = sum + hr[(head + i) % 8];
  valid = valid + 1;
  i = i + 1;
}
if (valid != 0) avgHr = sum / valid; else avgHr = 0;
map = dbp + (sbp - dbp) / 3;
if (sbp != 0 and hr[(head + 7) % 8] / sbp > 0.9) level = 2; // shock index
spo2 = read(SPO2);
if (spo2 < 90.0 or read(SPO2) < 92.0 and temp > 38.5) level = level + 1;
if ((map < 65.0 or avgHr > 130.0) and not (p.age < 18)) level = 3;
switch (level) {
  case 0: break;
  case 1: notify(STATION, 1); break;
  case 2: notify(STATION, 2); // intended fall-through
  case 3: page(oncall(p.bed), level); break;
  default: notify(STATION, 9); // an unexpected level must never be silent
}
