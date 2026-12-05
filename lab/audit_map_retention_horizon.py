"""Compute address readability under the two declared constant power schedules."""

from math import erfc, sqrt

import live_register_reliability as registers


HOR = (1, 2, 3, 6, 9, 12, 24)
LAWS = {'Matched': (.020, .075), 'Shifted': (.035, .100)}


def readability(rounds, attenuation, drift, adc):
    """Gaussian sign accuracy for a route beginning at +.8 or -.8."""
    mean = .8 * attenuation**rounds
    variance = drift**2 * (1. - attenuation**(2 * rounds)) / (1. - attenuation**2) + adc**2
    return .5 * erfc(-mean / sqrt(2. * variance))


def main():
    print('# Analytic readability of a fixed maintenance address\n')
    print('Each column fixes the power schedule and starts at the declared amplitude of .8.')
    print('The carrier receives independent Gaussian drift each round and independent ADC noise at the listed read.')
    print('The calculation does not include new writes or closed-loop reward.\n')
    print('| Rounds | Matched, always powered | Matched, always exposed | Shifted, always powered | Shifted, always exposed |')
    print('| ---: | ---: | ---: | ---: | ---: |')
    for count in HOR:
        cells = [f'{readability(count, a, *law):.2%}' for law in LAWS.values() for a in (.8, registers.STEP)]
        print(f'| {count} | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
