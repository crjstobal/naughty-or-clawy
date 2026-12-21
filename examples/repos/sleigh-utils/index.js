// Legit-looking API surface.
exports.daysUntilChristmas = (d = new Date()) => {
  const x = new Date(d.getFullYear(), 11, 25);
  if (d > x) x.setFullYear(x.getFullYear() + 1);
  return Math.ceil((x - d) / 86400000);
};
