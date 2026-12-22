# id22_beam_ray_tracing
A python script to build an interactive view of ray trace of ESRF ID22's diffractometer.

This script output an interactive html demonstrating the path of beam leaving sample, reflected by Si 111 multianalyzer crystals, arriving at the pixel-counting Dectris Cd-Te detector. It helps users of interest to understand the background of angular correction ('advanced processing') in place at ESRF ID22, which leads to the output of 'high-resolution' PXRD pattern.

<img width="2554" height="1264" alt="image" src="https://github.com/user-attachments/assets/0e3d8357-b359-4d78-b113-aa4c4e21fb90" />


The script is based on beamline technical papers:
 - J. Synchrotron Rad. (2023). 30, 1003–1012
 - J. Appl. Cryst. (2021). 54, 1088–1099
 - J. Appl. Cryst. (2018). 51, 1721–1733
