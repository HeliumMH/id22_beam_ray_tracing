# id22_beam_ray_tracing
A python script to build an interactive view of ray trace of ESRF ID22's diffractometer.

This script output an interactive html demonstrating the path of beam leaving sample, reflected by Si 111 multianalyzer crystals, arriving at the pixel-counting Dectris Cd-Te detector. It helps users of interest to understand the background of angular correction ('advanced processing') in place at ESRF ID22, which leads to the output of 'high-resolution' PXRD pattern.

<img width="2466" height="1254" alt="image" src="https://github.com/user-attachments/assets/784ddf7d-25dc-42c1-848c-2e4e3b4f00ad" />



The script is based on beamline technical papers:
 - J. Synchrotron Rad. (2023). 30, 1003–1012
 - J. Appl. Cryst. (2021). 54, 1088–1099
 - J. Appl. Cryst. (2018). 51, 1721–1733
