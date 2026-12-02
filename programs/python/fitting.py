
## Matthew A. Dorsey
## @mad-mpikg
## matthew.dorsey@mpikg.mpg.de
## Max Planck Institute for Colloids and Interfacial Sciences
## 2026.04.17

## FILENAME: projects/pv-fitting.py
## PURPOSE: comparing fit viscoelastic model to poroelastic simulation data.


## MODULES
# native
import sys, os, math
import copy
import glob
# conda
import pandas as pd
from scipy.interpolate import CubicSpline
# plotting
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
import matplotlib.legend as mlegend
# local - febio
from febio.job import Job, gen_log_scale_range
from febio.sweep import Sweep
from febio.optimization import Optimization as Opt
from febio.simulation import Simulation
from febio.feb.model_file import ModelFile
from febio.feb.optimization_file import OptimizationFile as OptFile
from febio.slurm.submit import gen_slurm_script
from mod_parm.poroelastic_modulation import constant_bulk_modulus, constant_permeability, constant_length_scale, frequency_sweep
from util.smoothie import log2lin, lin2log
# local - plotting
from plot.figure import Figure
from plot.plot import gen_plot


## PARAMETERS
## SIMULATION PARAMETERS
# default amplitude during oscillation phase
default_oscillation_amplitude = 0.001
# default relxation time between starting the oscillation phase
default_relaxation_time = 10000
# default loading depth during initial loading
default_loading_depth = 0.005
# dictionary used to map length scale to febio model files
dict_feb = {'0.05': "z_0050", '0.08': "z_0080", '0.125': "z_0125", '0.2': "z_0200", '0.5': "z_0500", '1.0': "z_1000"}
# dictionary used for viscoelastic model files
# default feb model for viscoleastic simulations
default_feb_ve = "models/bend/bend_ve.feb"
# default feb model for poroelastic simulations
default_feb_pe = "models/bend/mesh/bend/bend_n15.feb"

# POROELASTIC MODEL
# permeabilityOptimization
default_perm = 0.0001
# elastic modulus
default_emod = 0.5
# length scale
default_z = 0.125
# sweep
default_n_period = 20

## PERMEABILITY MODULATION
# default minimum permeability to test
default_permeability_low = 0.00001
# default maximum permeability to test
default_permeability_high = 0.001
# default number of permerabilities to test
default_permeability_n = 5

## ELASTIC MODULUS MODULTATION
# default minimum elastic modulus to test
default_emod_low = 0.05
# default maximum elastic modulus to test
default_emod_high = 5.
# default number of elastic moduli to test
default_emod_n = 5

## VISCOELASTIC OPTIMIZATION
# path to objective function in feb file
obj_fun = "fem.rigidbody('Material2').Fz"
# amount by which the object function needs to be reduced to match the specified data
obj_tol = 1.0e-19
# gamma min, max, start, and name
gamma_min = 0.0000001
gamma_max = 100.
gamma_start = 0.1
gamma_key = 'g1_opt'
gamma_name = "fem.material('Material1').g1"
gamma_xml = "Material/material[@id='1']/g1"
# tau min, max, start, and name
tau_min = 0.01
tau_max = 100000.
tau_start = 10.
tau_key = 't1_opt'
tau_name = "fem.material('Material1').t1"
tau_xml = "Material/material[@id='1']/t1"
# elastic modulus min, max, start, and name
emod_min = 0.35
emod_max = 0.55
emod_start = 0.45
emod_key = 'E_opt'
emod_name = "fem.material('Material1').elastic.E"
emod_xml = "Material/material[@id='1']/elastic/E"

## VISCOELASTIC SOLUTION
# normalized gamma values assuming emperical scaling values
gamma_x_norm = [3000, 2249.68262799737, 1687.02397557105, 1265.08951028575, 948.683298050515, 711.412111698498, 533.483823011678, 400.056429648998, 300.00000000000, 224.968262799738, 168.702397557105, 126.508951028575, 94.8683298050517, 71.1412111698499, 53.3483823011679, 40.0056429648999, 30.0000000000001, 22.4968262799738, 16.8702397557105, 12.6508951028575, 9.48683298050517, 7.114121116985, 5.33483823011679, 4.00056429648999, 3.00000000000001, 2.24968262799738, 1.68702397557105, 1.26508951028575, 0.948683298050517, 0.711412111698499, 0.533483823011679, 0.400056429648999, 0.300000000000001]
gamma_y_norm = [0.178243533806054, 0.176870108157661, 0.175226061513786, 0.173372937277569, 0.171239711707948, 0.168785108321504, 0.166001804558484, 0.162916743604243, 0.159556962180916, 0.155952510461735, 0.152145698315305, 0.148172455890445, 0.144095271888075, 0.139797687659573, 0.13513256853283, 0.129677758876466, 0.122912194585724, 0.114304480975313, 0.10368100757383, 0.0916533636146685, 0.0796069646891092, 0.0689231611469557, 0.0602241756170665, 0.0532868185199569, 0.0474592267618035, 0.0421094028228456, 0.0369749435704413, 0.032241921777961, 0.0282688756493337, 0.0252244999916803, 0.0231439805131177, 0.0217793818917523, 0.0209670933838213]
# normalized tau values assuming emperical scaling values
tau_x_norm = [3000.00000000001, 2249.68262799738, 1687.02397557105, 1265.08951028575, 948.683298050517, 711.412111698499, 533.483823011679, 400.056429648998, 300.000000000001, 224.968262799737, 168.702397557105, 126.508951028575, 94.8683298050516, 71.1412111698498, 53.3483823011678, 40.0056429648998, 30.0000000000001, 22.4968262799737, 16.8702397557105, 12.6508951028575, 9.48683298050516, 7.11412111698499, 5.33483823011678, 4.00056429648998, 3.00000000000001, 2.24968262799737, 1.68702397557105, 1.26508951028575, 0.948683298050516, 0.711412111698499, 0.533483823011678, 0.400056429648998, 0.300000000000001]
tau_y_norm = [0.00644664629339529, 0.006446646328125, 0.00888185355758451, 0.00991230659107528, 0.0115044790784642, 0.013288227130556, 0.015049977366884, 0.0176215773604594, 0.0207027205513389, 0.0242933374385408, 0.0284719977733633, 0.0331992373656686, 0.0386358317184845, 0.0444793073881697, 0.0504847945964909, 0.0570436691652412, 0.0647982568365438, 0.0746280186345372, 0.0887970154967621, 0.111415121545953, 0.146869712100459, 0.200719952583203, 0.278780437737134, 0.386453203462037, 0.529516764328288, 0.72345243030865, 1.00443746756456, 1.44399052086906, 2.13643134394215, 3.48006841363931, 5.6682297530269, 9.52654917150592, 15.4424238058544]

## POROELASTIC RESULTS
# key for hysterseis property
hys_key = 'hys'
# key for power property
pow_key = 'hys-pow'
# key for storage modulus property
sm_key = 'store_mod'
# key for loss modulus property
lm_key = 'loss_mod'
# key for phase shift
ps_key = 'phase_shift'
# list of simulation properties
prop_list = [hys_key, pow_key, sm_key, lm_key, ps_key]
# scaling integers for time
f_scale_l = 2
f_scale_k = -1
f_scale_e = -1
# scaling integers applicable to poroelastic properties for each model parameter
p_scale_l = {hys_key: -3, pow_key: -1, sm_key: -1, lm_key: -1, ps_key: 0}
p_scale_k = {hys_key:  0, pow_key: -1, sm_key:  0, lm_key:  0, ps_key: 0}
p_scale_e = {hys_key: -1, pow_key: -2, sm_key:  -1, lm_key:  -1, ps_key: 0}
# x axis frequency label
freq_ax_label = "Angular Frequency ($Hz, 2 \\pi T^{{-1}}$)"
# x axis frequency label - normalized
freq_ax_label_norm = "Normalized Angular Frequency \n($\\omega^{{*}} = \\omega \\cdot (\\ell^{{2}} \\cdot E^{{-1}} \\cdot K^{{-1}}) $)"
# y axis property labels - normalization
hys_ax_label = {hys_key: "Dissipated Enegy ($J$)",
                pow_key: "Power ($Watts$)",
                sm_key: "Storage Modulus ($MPa$)",
                lm_key: "Loss Modulus ($MPa$)",
                ps_key: "Phase Shift (Radians)"}
# y-axis property labels - normalization
hys_ax_label_norm = {hys_key: "Normalized Dissipated Energy\n($W^{{*}} = W \\cdot (\\ell^{{-3}} \\cdot E^{{-1}})$)",
                    pow_key: "Normalized Power \n($P^{*} = P \\cdot (\\ell^{{-1}} \\cdot E^{{-2}})$)",
                    sm_key: "Normalized Storage Modulus\n($E'^{{*}} = E' \\cdot (\\ell^{{-1}} \\cdot E^{{-1}})$)",
                    lm_key: "Normalized Loss Modulus\n($E''^{{*}} = E'' \\cdot (\\ell^{{-1}} \\cdot E^{{-1}}))$",
                    ps_key: "Normalized Phase Shift\n($\\delta^{{*}} = \\delta$)"}

## LISSAJOUR CURVE
# scaling integers for displacement amplitude
lj_d_scale_l = -1
lj_d_scale_k = 0
lj_d_scale_e = 0
# scaling integers for force amplitude
lj_f_scale_l = -2
lj_f_scale_k = 0
lj_f_scale_e = -1
# axis labels
lj_d_label = "Displacement Amplitude (mm)"
lj_d_label_norm = "Reduced Displacement Amplitude\n($A_D^* = A_D \\, \\cdot \\, \\ell^{{-1}} $)"
lj_f_label = "Force Amplitude (mN)"
lj_f_label_norm = "Reduced Force Amplitude\n($A_F^* = A_F \\, \\cdot \\, (\\ell^{{-2}} \\, E^{{-1}}) $)"

## VISCOELASTIC FITTING RESULTS
# key for viscoelastic bulk modulus parameter
bm_key = 'E_opt'
# key for viscoelastic relaxation constant parameter
g_key = 'g1_opt'
# key for viscoealstic time constant parameter
t_key = 't1_opt'
# key for viscoelastic fitting error
er_key = 'obj_val'
# list of optimization properties
opt_list = [bm_key, g_key, t_key, er_key]
# scaling integers applicable to optimized viscoelastic properties of each model parameters
o_scale_l = {bm_key: 0, g_key: 0, t_key: -2, er_key: 0}
o_scale_k = {bm_key: 0, g_key: 0, t_key: 1, er_key: 0}
o_scale_e = {bm_key: -1, g_key: 0, t_key: 1, er_key: 0}
# yaxis label for each viscoelastic optimization parameter
opt_fig_yaxis_label = {bm_key: "Bulk Modulus ($\\kappa$)",
                    g_key: "Relaxation Constant ($\\gamma$)",
                    t_key: "Time Constant ($\\tau$)",
                    er_key: "Fitting Error"}
# yaxis label for each viscoelastic optimization parameter - normalized
opt_fig_yaxis_label_norm = {bm_key: "Normalized Bulk Modulus\n($k^{{*}} = k \\cdot (E^{{-1}})$)",
                            g_key: "Normalized Relaxation\nConstant ($\\gamma^{{*}} = \\gamma$)",
                            t_key: "Normalized Time Constant\n($\\tau^{{*}} = \\tau * (\\ell^{{-2}} \\, \\cdot \\, K^{{1}} \\, \\cdot \\, E^{{1}})$)",
                            er_key: "Fitting Error"}

## PLOTTING
## defaults
# default figure dpi
default_figure_dpi = 300
# default subtitle label font size
default_subtitle_label_font_size = 16
# default axis label font size
default_axis_label_font_size = 18
# default axis tick font size
default_tick_font_size = 14
# default legend font size
default_legend_font_size = 12
# default marker size
default_marker_size = 5
# default colormap
default_cmap = "Pastel1"
# default line width)
default_line_width = 2
## colors
# set2 color
s2 = plt.cm.Set2
# set2 - cyan
s2_cyan = s2(0)
# set2 - red
s2_red = s2(1)
# set2 - purple
s2_purple = s2(2)
# tab20 colors
# tab20 color map
t20 = plt.cm.tab20
# tab - blue - dark
t20_blue_dark = t20(0)
# tab - blue - light
t20_blue_light = t20(1)
# tab - organge - dark
t20_orange_dark = t20(2)
# tab - orange - light
t20_orange_light = t20(3)
# tab - green - dark
t20_green_dark = t20(4)
# tab - green - light
t20_green_light = t20(5)
# tab - red - dark
t20_red_dark = t20(6)
# tab - red - light
t20_red_light = t20(7)
# tab - purple - dark
t20_purple_dark = t20(8)
# tab - purple - light
t20_purple_light = t20(9)
# tab - pink - dark
t20_pink_dark = t20(12)
# tab - pink - light
t20_pink_light = t20(13)
## MARKER AND EDGE COLOR LIST
marker_list = [t20_red_light, t20_green_light, t20_orange_light, t20_blue_light, t20_purple_light, t20_pink_light]
edge_list = [t20_red_dark, t20_green_dark, t20_orange_dark, t20_blue_dark, t20_purple_dark, t20_pink_dark]


## METHODS
def update_ell (jd = None, update = False, force = False, add = False, results = False, show = False, save = False, saveto = None):
    """ update fit set where length scale is varied.

    Arguments:
    ----------
    None

    Returns:
    --------
    None
    """
    # list of possible length scales
    l_list = list(dict_feb.keys())
    # get all simulations in folder that match the pattern
    i = 0 # integer for incrementation
    vd = [] # list of valid directories
    ld = [] # list of labels for each dictionary
    while True:
        # increment, check if directory exists
        i += 1
        d = "{0}z{1}".format(jd, i)
        if not os.path.exists(d): break
        j = Job(d, 'pe')
        vd.append(d)
        ld.append("$\\ell = {0:.2e} mm$".format(float(l_list[i - 1])))
        # add timescale
        if add: add_fit_timescales(jd = jd, jn = "z{0}".format(i))
        # update directory
        if update: update_fit(jd = jd, jn = "z{0}".format(i), force = force, overwrite = True)

    # check the save directory if specified
    if saveto is None or not os.path.exists(saveto):
        saveto = "{0}results/".format(jd)
    if results:
        # lissajou curves
        for b in [True, False]: # both with and without norm
            for p in prop_list: # each poroelastic property
                fig_poro_res(jd = vd, prop = p, ld = ld, norm = b, show = show, save = save, saveto = saveto + "pe/")
            for i in range(j.get_sim_num()): # loop through each simulation
                fig_lj(jd = vd, jn = ["pe" for j in range(len(vd))], n = [i for j in range(len(vd))], ld = ld, norm = b, show = False, save = save, saveto = saveto + "opt/")
        # optimization results
        for o in opt_list:
            for b in [True, False]:
                fig_opt_res(jd = vd, opt = o, ld = ld, norm = b, show = show, save = save, saveto = saveto + "lj/")

def update_emod (jd = None, update = False, force_emod = False, force_gamma = False, force_tau = False, add = False, results = False, show = False, save = False, saveto = None):
    """ update fit where the elastic modulus is being varied.

    Arguments:
    ----------
    jd : str
        path to job directory which contains elastic modulus fit.
    update : bool
        determines if the directory should be updated based on its current
        iteration in the fitting routine
    force_emod : bool
        during optimization, force bulk modulus to take a predeterimine value.
    force_gamma : bool
        during optimization, force realxation constant to take a predetermined value.
    force_tau : bool
        during optimization, force time constant to take a predetermined value.
    add : bool
        add time scales to all simulations before updating
    results : bool
        show / save results
    show : bool
        display results to GUI ('results' must be 'True')
    save : bool
        save figures and data files ('results' must be 'True')
    saveto : str
        path to save files ('results' must be 'True', save must be 'True')

    Returns:
    --------
    None
    """
    # get all simulations in folder that match the pattern
    i = 0 # integer for incrementation
    vd = [] # list of valid directories
    ld = [] # list of labels for each dictionary
    while True:
        # increment, check if directory exists
        i += 1
        d = "{0}e{1}/".format(jd, i)
        if not os.path.exists(d): break
        j = Job(d, 'pe')
        vd.append(d)
        ld.append("$E = {0:.2e} \\, MPa$".format(float(j.get_key_value('E', 1))))
        # add timescale
        if add: add_fit_timescales(jd = jd, jn = "e{0}".format(i))
        # update directory
        if update: update_fit(jd = jd, jn = "e{0}".format(i), force_emod = force_emod, force_gamma = force_gamma, force_tau = force_tau, overwrite = True)

    ## check arguments
    # check the save directory if specified
    if saveto is None or not os.path.exists(saveto):
        saveto = "{0}results/".format(jd)
    if results:
        # optimization results
        for o in opt_list:
            for b in [True, False]:
                fig_opt_res(jd = vd, opt = o, ld = ld, norm = b, show = show, save = save, saveto = saveto + "opt/")
        # lissajou curves
        for b in [True, False]: # both with and without norm
            for p in prop_list: # each poroelastic property
                fig_poro_res(jd = vd, prop = p, ld = ld, norm = b, show = show, save = save, saveto = saveto + "pe/")
            for i in range(j.get_sim_num()): # loop through each simulation
                fig_lj(jd = vd, jn = ["pe" for j in range(len(vd))], n = [i for j in range(len(vd))], ld = ld, norm = b, show = False, save = save, saveto = saveto + "lj/")

def update_perm (jd = None, update = False, force_emod = False, force_gamma = False, force_tau = False, add = False, results = False, show = False, save = False, saveto = None):
    """ update set of fitting experiments in which the permeability is varied.

    Arguments:
    ----------
    jd : str
        path to job directory which contains elastic modulus fit.
    update : bool
        determines if the directory should be updated based on its current
        iteration in the fitting routine
    force_emod : bool
        during optimization, force bulk modulus to take a predeterimine value.
    force_gamma : bool
        during optimization, force realxation constant to take a predetermined value.
    force_tau : bool
        during optimization, force time constant to take a predetermined value.
    force : bool
        force the elastic modulus and relaxation constant when optimizing
        the solution.
    add : bool
        add time scales to all simulations before updating
    results : bool
        show / save results
    show : bool
        display results to GUI ('results' must be 'True')
    save : bool
        save figures and data files ('results' must be 'True')
    saveto : str
        path to save files ('results' must be 'True', save must be 'True')

    Returns:
    --------
    None
    """
    # get all simulations in folder that match the pattern
    i = 0 # integer for incrementation
    vd = [] # list of valid directories
    ld = []
    while True:
        # increment, check if directory exists
        i += 1
        d = "{0}k{1}".format(jd, i)
        if not os.path.exists(d): break
        j = Job(d, 'pe')
        vd.append(d)
        ld.append("$K = {0:.2e} \\, mm^{{4}} / N \\cdot s$".format(float(j.get_key_value('K', 1))))
        # add timescale
        if add: add_fit_timescales(jd = jd, jn = "k{0}".format(i))
        # update directory
        if update: update_fit(jd = jd, jn = "k{0}".format(i), force_emod = force_emod, force_gamma = force_gamma, force_tau = force_tau, overwrite = True)

    # check the save directory if specified
    if saveto is None or not os.path.exists(saveto):
        saveto = "{0}results/".format(jd)
    if results:
        # optimization results
        for o in opt_list:
            for b in [True, False]:
                fig_opt_res(jd = vd, opt = o, ld = ld, norm = b, show = show, save = save, saveto = saveto + "opt/")
        # lissajou curves
        for b in [True, False]: # both with and without norm
            for p in prop_list: # each poroelastic property
                fig_poro_res(jd = vd, prop = p, ld = ld, norm = b, show = show, save = save, saveto = saveto + "pe/")
            for i in range(j.get_sim_num()): # loop through each simulation
                fig_lj(jd = vd, jn = ["pe" for j in range(len(vd))], n = [i for j in range(len(vd))], ld = ld, norm = b, show = False, save = save, saveto = saveto + "lj/")

def vary_fit_ell (jd = None, perm = default_perm, emod = default_emod, z = default_z, osc_amp = default_oscillation_amplitude, relax_time = default_relaxation_time, load_depth = default_loading_depth, min_freq = None, max_freq = None, norm = False):
    """

    """

    ## check method arguments
    # jd must be specified
    if jd is None:
        print("ERROR :: fitting.vary_fit_perm() :: job directory 'jd' must be specified.")
        return False

    # loop through each length scale directory
    l_list = list(dict_feb.keys())
    for i in range(len(l_list)):
        l = l_list[i]
        # location of model files for corresponding length scale
        pe_feb = "/home/mpikg/dorsey/Desktop/biphasic/models/bend/scale/" + dict_feb[l] + "/bend_pe.feb"
        ve_feb = "/home/mpikg/dorsey/Desktop/biphasic/models/bend/scale/" + dict_feb[l] + "/bend_ve.feb"
        # init fit
        init_fit(jd = jd, jn = "z{0}".format(i+1), emod = emod, perm = perm, z = float(l), osc_amp = osc_amp, relax_time = relax_time, load_depth = load_depth, min_freq = min_freq, max_freq = max_freq, norm = norm, pe_feb = pe_feb, ve_feb = ve_feb)

def vary_fit_perm (jd = None, k_lo = default_permeability_low, k_hi = default_permeability_high, k_n = default_permeability_n, emod = default_emod, z = default_z, osc_amp = default_oscillation_amplitude, relax_time = default_relaxation_time, load_depth = default_loading_depth, min_freq = None, max_freq = None, norm = False):
    """ initialize a series of fitting where the permeability varies.

    Arguments:
    ----------
    jd : str
    k_lo : float
    k_hi : float
    k_n : int
    emod : float
    z : float
    osc_amp : float
    relax_time : float
    load_depth : float
    min_freq : float
    max_freq : float
    norm : bool

    Returns:
    --------
    bool
        'True' if successful, else 'False'
    """

    ## check method arguments
    # jd must be specified
    if jd is None:
        print("ERROR :: fitting.vary_fit_perm() :: job directory 'jd' must be specified.")
        return False
    # check that z exists in the feb dictionary for poroelastic and viscoelastic jobs
    z_str = str(z)
    if z_str not in list(dict_feb.keys()):
        print("ERROR :: fitting.vary_fit_perm() :: length scale value 'z' ('') does not correspond to any values in 'dict_feb'.")
        return False
    #

    # loop through k, initialize fitting jobs
    k_list = gen_log_scale_range(n = k_n, min_val = k_lo, max_val = k_hi)
    for i in range(len(k_list)):
        # establish the permeability value
        k_val = k_list[i]
        # get the viscoelastic and poroelastic models corresponding to the length scale
        pe_feb = "/home/mpikg/dorsey/Desktop/biphasic/models/bend/scale/" + dict_feb[z_str] + "/bend_pe.feb"
        ve_feb = "/home/mpikg/dorsey/Desktop/biphasic/models/bend/scale/" + dict_feb[z_str] + "/bend_ve.feb"
        # init fit
        ## TODO add length scale as constant parameter to pe config.
        init_fit(jd = jd, jn = "k{0}".format(i+1), emod = emod, perm = k_val, z = z, osc_amp = osc_amp, relax_time = relax_time, load_depth = load_depth, min_freq = min_freq, max_freq = max_freq, norm = norm, pe_feb = pe_feb, ve_feb = ve_feb)

def vary_fit_elastic_modulus (jd = None, e_lo = default_emod_low, e_hi = default_emod_high, e_n = default_emod_n, perm = default_perm, z = default_z, osc_amp = default_oscillation_amplitude, relax_time = default_relaxation_time, load_depth = default_loading_depth, min_freq = None, max_freq = None, norm = False):
    """ initialize a series of fitting experiments where the elastic modulus varies.

    Arguments:
    ----------
    jd : str
        path to directory that contains job.
    e_lo : float
        lowest elastic modulus value to test
    e_hi : float
        highest elastic modulus value to test
    e_n : int
        number of different elastic moduli to test, including the highest and lowest
    perm : float
        constant permeability assigned to the biphasic materil.
    z : float
        length scale to used, correspond to model
    osc_amp : float
        oscillation amplitude assigned after pre-loading
    relax_time : float
        length of time (seconds) the material is allowed to relax
    load_depth : float
        depth of pre-stress loading
    min_freq : float
        lowest frequency to test
    max_freq : float
        highest frequency to test
    norm : bool
        determines if the frequency values passed to method are already normalized

    Returns:
    --------
    bool
        'True' if operation was successful, else 'False'
    """
    ## check method arguments
    # jd must be specified
    if jd is None:
        print("ERROR :: fitting.vary_fit_elastic_modulus() :: job directory 'jd' must be specified.")
        return False
    # check that z exists in the feb dictionary for poroelastic and viscoelastic jobs
    z_str = str(z)
    if z_str not in list(dict_feb.keys()):
        print("ERROR :: fitting.vary_fit_elastic_modulus() :: length scale value 'z' ('') does not correspond to any values in 'dict_feb'.")
        return False
    #

    # loop through k, initialize fitting jobs
    e_list = gen_log_scale_range(n = e_n, min_val = e_lo, max_val = e_hi)
    for i in range(len(e_list)):
        # establish the permeability value
        e_val = e_list[i]
        print(e_val)
        # get the viscoelastic and poroelastic models corresponding to the length scale
        pe_feb = "/home/mpikg/dorsey/Desktop/biphasic/models/bend/scale/" + dict_feb[z_str] + "/bend_pe.feb"
        ve_feb = "/home/mpikg/dorsey/Desktop/biphasic/models/bend/scale/" + dict_feb[z_str] + "/bend_ve.feb"
        # init fit
        ## TODO add length scale as constant parameter to pe config.
        init_fit(jd = jd, jn = "e{0}".format(i + 1), emod = e_val, perm = perm, z = z, osc_amp = osc_amp, relax_time = relax_time, load_depth = load_depth, min_freq = min_freq, max_freq = max_freq, norm = norm, pe_feb = pe_feb, ve_feb = ve_feb)

# start fitting job
def init_fit (jd = None, jn = None, emod = default_emod, perm = default_perm, z = default_z, osc_amp = default_oscillation_amplitude, relax_time = default_relaxation_time, load_depth = default_loading_depth, min_freq = None, max_freq = None, norm = False, pe_feb = default_feb_pe, ve_feb = default_feb_ve):
    """ initialize the parameters and model files for fitting routine.

    a fitting routine contains three parts: first, data is generated from a
    poroelasic model for beam bending. The poroelastic model parameters are
    the elastic modulus (emod), the permeability (perm), and the length scale
    (z). the beam bending model has two parameters, which are the loading
    depth (load_depth - the depth the tip displaces the beam during the pre-
    stress phase) and the oscillation amplitude (osc_amp - the amplitude of
    oscillation during the oscillation phase).

    second: stress-strain data is taken from the final complete oscillation
    cycle of the poroelastic simulation. the data is provided to a viso-
    elastic beam bending model ('feb_ve') which has the exact same
    dimensions. during optimization, the viscoelastic model parameters
    are adjusted until the viscoelastic model reproduces the exact same
    stress-strain data as the poroelastic model.

    third: the optimal parameters provided during optimization are validated
    by running one final simulation where the stress-strain data is reproduced.

    This is performed at several time scales to determine the how the optimal
    viscoelastic parameters change with time scale overtime.

    here, two time scales are selected (min_freq and max_freq), which are meant
    to be the boundaries (outer edges) of the range of timescales which will
    be tested during fitting.

    Arguments:
    ----------
    jd : str
        path to location to save simulation directory
    jn : str
        name of simulation set
    emod : float (optional, default is 'default_emod')
        value of elastic modulus used in material model
    perm : float (optional, default is 'default_perm')
        value of permeability using in material model
    z : float (optional, default iis 'default_z')
        value of model length scale (must match length scale of feb model)
    osc_amp : float (optional, default is 'default_oscillation_amplitude')
        amplitude during oscillation phase
    relax_time : float (optional, default is 'default_relaxation_time')
        time between loading and oscillation phase
    load_depth : float (optional, default is 'default_loading_depth')
        depth of initial indentation before relxation and oscillation phases
    min_freq : float (optional)
        minimum oscilation period to test (if unspecified, minimum period is
        two orders of magnitude less than the resonant timescale)
    max_freq : float (optional)
        maximum oscillation period to test (if unspecified, maximum period is
        two orders of magnitude greater than the resonant timescale)
    norm : bool
        if 'True', time scales provided ('min_freq' and 'max_freq') are
        relative to the poroelastic timescale determined by the poroelastic
        model parameters
    pe_feb : str (optional, default is 'default_feb_pe')
        path to base poroelastic model to use for simulation set
    ve_feb : str (optional, default is 'default_feb_ve')
        path to base viscoelastic mode to use for simulation set

    Returns:
    -----------
    None
    """
    ## check arguments

    ## establish timescales
    # estimate the critical period / frequency according to the poroelastic model parameters
    norm_fac = pow(emod, 1.) * pow(perm, 1.) * pow(z, -2.) # converts reduced time to real time according to poroelastic parameters
    crit_poro_freq = 30. * norm_fac # this is an emperically determined value

    # if frequency is unspecified in method call
    if max_freq is None:
        # default max freq. is two orders of magnitude
        # greater than the critical freq.
        max_freq = crit_poro_freq * 100
    elif norm:
        # the max freq provided is reduce, move to real time
        max_freq = max_freq * norm_fac

    # if the min frequency is unspecified in the method call
    if min_freq is None:
        # default min freq. is two orders of magnitude
        # less than the critical freq.
        min_freq = crit_poro_freq / 100
    elif norm:
        # if the minfreq was provided and normalized
        # move to real time
        min_freq = min_freq * norm_fac

    # convert frequency to period
    max_period = 2. * math.pi / min_freq # min_freq -> max_period
    min_period = 2. * math.pi / max_freq # max_freq -> min_period

    # notify the user of the estimate critical frequency
    print("NOTE :: fitting.init_fit() :: according to the poroelastic model parameters (e = {0:.2e} MPa, K = {1:.2e} mm^4/Ns, l = {2:.2e} mm), the resonant time scale will be {3:.2e} seconds or {4:.2e} Hz.".format(emod, perm, z, math.pi * 2. / crit_poro_freq, crit_poro_freq))
    if crit_poro_freq > (2. * math.pi):
        # notify the user if the resonant period is approaching the "speed limit"
        print("WARNING :: fitting.init_fit() :: the resonant frequency is approaching the resonant beam frequency ({0:.2e} seconds / {1:.2e} Hz).".format(0.1, math.pi * 2. * 10))

    ## create poroelastic job
    # set job parameters
    j_pe = Job("{0}{1}".format(jd, jn), 'pe')
    constant_bulk_modulus (job = j_pe, E_val = emod)
    constant_permeability (job = j_pe, K_val = perm)
    constant_length_scale (job = j_pe, L_val = z)
    ## assign the length scale
    # here the loading depth and oscillation amplitude are scaled by the the implicit geometric length scale
    frequency_sweep (job = j_pe,
        loading_depth = (z / default_z) * load_depth,
        relaxation_time = relax_time,
        oscillation_amplitude = (z / default_z) * osc_amp,
        period_low = min_period,
        period_high = max_period,
        period_n = 2) # initially, only two simulations are started
    # generate job parameters
    # save
    j_pe.generate_parameters()
    j_pe.save_config()
    j_pe.save_parameters()
    # j_pe.generate_parameterized_models(m = "{0}{1}/pe/pe.feb", overwrite = True)
    # generate model
    m_pe = ModelFile (pe_feb)
    m_pe.save_model (saveto = "{0}{1}/pe/".format(jd, jn), saveas = "pe.feb".format(jn))

    ## create optimization job
    job_opt = Job("{0}{1}".format(jd, jn), 'opt')
    # write pe parameters to ve job
    # NOTE: here, elastic modulus, gamma and tau are varied during optimization, and therefore do not need to fixed
    frequency_sweep (job = job_opt,
                    loading_depth = (z / default_z) * load_depth,
                    relaxation_time = relax_time,
                    oscillation_amplitude = (z / default_z) * osc_amp,
                    period_low = min_period,
                    period_high = max_period,
                    period_n = 2)
    # save parameters
    job_opt.generate_parameters()
    job_opt.save_config()
    job_opt.save_parameters()
    # generate model
    m_opt = ModelFile(ve_feb)
    m_opt.save_model(saveto = "{0}{1}/opt/".format(jd, jn), saveas = "opt.feb", overwrite = True)

    ## create viscoelastic job
    # viscoelatic job is exactly the same as the optimization job
    job_ve = copy.deepcopy(job_opt)
    job_ve.jn = 've'
    job_ve.generate_parameters()
    job_ve.save_config()
    job_ve.save_parameters()
    # the viscoelastic model is exactly the same as the optimization model
    m_opt.save_model(saveto = "{0}{1}/ve/".format(jd, jn), saveas = "ve.feb", overwrite = True)

def update_fit (jd = None, jn = None, overwrite = True, force_emod = False, force_gamma = False, force_tau = None, z_int = None):
    """ update fit job directories based on their status.
    
    Arguments:
    ----------
    jd : str
        path to location to save simulation directory
    jn : str
        name of simulation set
    overwrite : bool
        boolean that determines if existing files are overwritten
    force_emod : bool
        during optimization, force bulk modulus to take a predeterimine value.
    force_gamma : bool
        during optimization, force realxation constant to take a predetermined value.
    force_tau : bool
        during optimization, force time constant to take a predetermined value.

    Returns:
    --------
    None
    """
    ## esablish jobs, models
    ## TODO update results for each job
    j_pe = Job ("{0}{1}/".format(jd, jn), 'pe')
    j_op = Opt ("{0}{1}/".format(jd, jn), 'opt')
    j_ve = Job ("{0}{1}/".format(jd, jn), 've')
    m_pe = ModelFile ("{0}{1}/pe/pe.feb".format(jd, jn))
    m_op = ModelFile ("{0}{1}/opt/opt.feb".format(jd, jn))
    m_ve = ModelFile ("{0}{1}/ve/ve.feb".format(jd, jn))

    ## get the assigned poroelastic parameters from the poroelastic job
    e_val = float(j_pe.get_key_value (key = 'E', n = 1))
    k_val = float(j_pe.get_key_value (key = 'K', n = 1))
    l_val = float(j_pe.get_key_value (key = 'L', n = 1))
    if l_val is None: pass
    ## TODO is there a way to get the length scale from some aspect of the model files ..?

    # used for job naming
    if z_int is None:
        for l in list(dict_feb.keys()):
            if jn == dict_feb[l]:
                z_int = list(dict_feb.keys()).index(l) + 1

    ## check the progression of each job through the fitting routines
    # use poroelastic job hirearchy as Ansatz for 'opt' and 've' jobs
    for i in range(1, j_pe.get_sim_num() + 1):

        # establish job directories
        dir_pe = "{0}{1}/pe/{2}".format(jd, jn, j_pe.df_parm.iloc[i-1]['path'])
        dir_op = "{0}{1}/opt/{2}".format(jd, jn, j_pe.df_parm.iloc[i-1]['path'])
        dir_ve = "{0}{1}/ve/{2}".format(jd, jn, j_pe.df_parm.iloc[i-1]['path'])
        n = j_pe.df_parm.iloc[i-1]['n']

        ## update poroelastic routine
        # if method returns false, poroelastic simulation has not completed yet
        if not (update_poroelastic(jd = jd, jn = jn, i = i, overwrite = overwrite, z_int = z_int)): continue

        ## update optimization routine
        # poroelastic time constant
        tau_poro = (2. * math.pi / j_pe.df_parm.iloc[i-1]['OT']) * (pow(e_val, -1.) * pow(k_val, -1.) * pow(l_val, 2.))
        # set elastic modulus value
        e_min_bound, e_max_bound, emod_force_val = None, None, None
        if not force_emod:
            e_min_bound, e_max_bound = None, None
            if j_pe.get_sim_num() <= 2:
                e_min_bound = float(e_val) * (0.95)
                e_max_bound = float(e_val)
        else:
            emod_force_val = (0.48863 / 0.5) * e_val

        # set the gamma value
        gamma_force_val = None
        if force_gamma:
            # use cublic spline to estimate the proper gamma value by the normalized poroelastic time scale
            spline_gamma = CubicSpline(list(reversed(gamma_x_norm)), list(reversed(gamma_y_norm)))
            gamma_force_val = spline_gamma(tau_poro)
            # renormalize
            gamma_force_val = gamma_force_val * pow(e_val, -o_scale_e[g_key]) * pow(k_val, -o_scale_k[g_key]) * pow(l_val, -o_scale_l[g_key])

        # set the tau value
        tau_force_val = None
        if force_tau:
            # use the cubic spline to estimate the correct tau value according
            # to the normalized poroelastic time constant
            spline_tau = CubicSpline(list(reversed(tau_x_norm)), list(reversed(tau_y_norm)))
            tau_force_val = spline_tau(tau_poro)
            # renormalize
            tau_force_val = tau_force_val * pow(e_val, -o_scale_e[t_key]) * pow(k_val, -o_scale_k[t_key]) * pow(l_val, -o_scale_l[t_key])

        # attempt to update optimization
        if not (update_optimization(jd = jd, jn = jn, i = i, overwrite = overwrite, z_int = z_int, emod_force_val = emod_force_val, emod_min_val = e_min_bound, emod_max_val = e_max_bound, gamma_force_val = gamma_force_val, tau_force_val = tau_force_val)): continue

        continue

        ## VISCOELASTIC JOB
        # if the method returns False, viscoelastic simulation has not compeleted yet
        if not (update_viscoelastic(jd = jd, jn = jn, i = i, overwrite = overwrite, z_int = z_int)): continue

        ## ANALYSIS
        # update the results

# add fitting at selected time scale to job
def add_fit_timescales (jd = None, jn = None):
    """ add timescaled to fitting job.
    
    Arguments:
    ----------
    jd : str
        path to directory containing 'fit' job
    jn : str
        name of job in directory

    Returns:
    --------
    bool
        'True' if operation was successful, else 'False'
    """
    # get directories, model files for job
    j_pe = Job ("{0}{1}/".format(jd, jn), 'pe')
    j_op = Opt ("{0}{1}/".format(jd, jn), 'opt')
    j_ve = Job ("{0}{1}/".format(jd, jn), 've')
    m_pe = ModelFile ("{0}{1}/pe/pe.feb".format(jd, jn))
    m_op = ModelFile ("{0}{1}/opt/opt.feb".format(jd, jn))
    m_ve = ModelFile ("{0}{1}/ve/ve.feb".format(jd, jn))

    # get the time scales associated with the poroelastic job
    ts = j_pe.df_parm['OT'].tolist()
    # determine how many new timescales should be added
    if len(ts) == 2:
        n_up = 1 # add one more simulation
    elif len(ts) < 2:
        # error, must have at least two points
        print("ERROR :: fitting.add_fit_timescales() :: fit job '{0}' in '{1}' has less than two timescales, cannot add more.".format(jn, jd))
        return False
    else:
        n_up = (len(ts) - 1) / 2

    ## append new timescales to data frame
    cur_idx = 0 # current index
    prv_idx = 0 # previous index
    df_len = len(j_pe.df_parm.index)
    for idx, row in j_pe.df_parm.iterrows():
        # update time scales
        # skip the first row
        if idx != 0:
            # for each row, the new timescale is half way between the current and previous timescales
            j_pe.df_parm.loc[df_len + idx - 1] = row # copy

            # determine new time scale on log scale (!)
            ts_low = lin2log(j_pe.df_parm.iloc[idx - 1]['OT'])
            ts_high = lin2log(j_pe.df_parm.iloc[idx]['OT'])
            ts_new = log2lin((ts_low + ts_high) / 2)


            # adjust values
            j_pe.df_parm.loc[df_len + idx - 1, 'OT'] = ts_new
            j_pe.df_parm.loc[df_len + idx - 1, 'n'] = j_pe.df_parm['n'].max() + 1
            j_pe.df_parm.loc[df_len + idx - 1, 'id'] = 'OT{0}'.format(j_pe.df_parm.loc[df_len + idx - 1, 'n'])
            j_pe.df_parm.loc[df_len + idx - 1, 'path'] = "job/OT{0}/".format(j_pe.df_parm.loc[df_len + idx - 1, 'n'])

        # update indicies
        cur_idx = idx + 1
        prv_idx = idx

    # save updated data frame to simulation directories
    # sort list
    j_pe.df_parm = j_pe.df_parm.sort_values(by=['OT'])
    # save
    j_pe.save_parameters(overwrite = True)
    j_pe.jn = "opt"
    j_pe.save_parameters(overwrite = True)
    j_pe.jn = "ve"
    j_pe.save_parameters(overwrite = True)

# update poroelastic jobs in fit job
def update_poroelastic (jd = None, jn = None, i = None, overwrite = True, z_int = None):
    """ update the poroelastic portion of the fit jobs

    Parameters:
    -----------
    jd : str
        path to directory with contains the job
    jn : str
        name of job in directory 'jd'
    i : int
        integer corresponding to index number in parameter file
    overwrite : bool
        overwrite existing files if they are incomplete
    z_int : int (optional)
        correspond to index in 'dict_feb'

    Returns:
    --------
    bool
        'True' if job has been completed successfully; else 'False'.
    """
    ## establish job and model file
    j_pe = Job ("{0}{1}/".format(jd, jn), 'pe')
    m_pe = ModelFile ("{0}{1}/pe/pe.feb".format(jd, jn))

    ## check arguments
    # check job paths
    if not (j_pe.has_parameters()):
        print("ERROR :: fitting.update_poroelastic() :: job 'pe' does not exist in '{0}{1}'.".format(jd, jn))
        return False
    # check n
    if not (j_pe.has_simulation(i)):
        print("ERROR :: fitting.update_poroelastic() :: simulation integer 'i={0}' does not exist in job '{1}{2}/pe/'.".format(i, jd, jn))
        return False

    ## check the directory
    # establish simulation directory
    dir_pe = "{0}{1}/pe/{2}".format(jd, jn, j_pe.df_parm.iloc[i-1]['path'])
    n = j_pe.df_parm.iloc[i-1]['n']
    jobid = "p{0}".format(n)
    if not (z_int is None): jobid = "z{0}-p{1}".format(z_int, n)
    else: jobid = "{0:s}-p{1}".format(jn, n)
    # if the directory does not eixst
    if not os.path.exists(dir_pe):
        ## establish the simulation
        # if it does not exist, make the directory
        os.makedirs(dir_pe)
        # parameterize model, save to simulation directory
        j_pe.parameterize_model(m = m_pe, n = n).save_model(saveto = dir_pe, saveas = "{0}.feb".format(jobid), overwrite = overwrite)
        # write slurm file
        gen_slurm_script (filepath = "{0}{1}.slurm.sub".format(dir_pe, jobid),
            jobid = jobid,
            feb_file = "{0}{1}.feb".format(j_pe.get_simulation(i).get_simulation_path(), jobid),
            time_limit = "40:00", # twenty minute time limit
            del_feb = True,
            del_xplt = True)
        return False # job not completed yet
    else: # if the simulation directory exists
        ## has the simulation completed?
        if not os.path.exists(dir_pe + "febio4.job.out"): return False
        elif not os.path.exists(dir_pe + "febio4.out.csv"):
            # in this case, the outfile exists by the csv file does not
            # attempt to parse the results from the logfile
            success = j_pe.get_simulation(i).parse_logfile()
            if not success: return False # simulation not completed yet
            # past here, results were written and ready for optimization phase

    return True

# add optimization routine
def update_optimization (jd = None, jn = None, i = None, overwrite = True, z_int = None, emod_force_val = None, emod_start_val = None, emod_max_val = None, emod_min_val = None, gamma_force_val = None, gamma_start_val = None, gamma_max_val = None, gamma_min_val = None, tau_force_val = None, tau_start_val = None, tau_max_val = None, tau_min_val = None):
    """ update optimization portion of fitting routine.

    here, the optimization portion of a fitting routine is updated. First, the
    routine checks if the data from the poroelastic portion of the fitting
    process has been completed. If it has, then it uses the force data from
    the final cycle of the poroelastic simulation to generate an optimization
    process in which up to three viscoelastic parameters for the SLS model
    are optimized to reproduce the force data.

    For any initial optimization process, this routine generated an optimization
    file in which all three viscoelastic parameters (bulk modulus, time constant,
    and relaxation constant) can all be a wide range of values with bounds ranging
    between the default values specified as parameters in the module (e.g.
    'gamma_low').

    Additional, this method allows the user to optionally assign the starting
    value and the bounds for any or all of the viscoelastic parameters used
    in the optimization search. For example, in the case of the bulk modulus,
    if ...

    If two optimization jobs which timescales (period, frequency) which bound the
    simulation in question (here, 'i') have been completed, this routine uses
    the results from those opimization routines to bound the search space used
    by the optimization file for this job. For example, if two optimization job
    have been completed, where one timescale is less than the current timescale
    and another greater than the current timescale, then this routine takes, for
    example, the time constant from either of those bounded optimization routines
    and assumes that the time constant for the current simulation cannot be
    greater than or less than the time constant for the bounding simulations.


    Arguments:
    ----------
    jd : str
        path to directory with contains the job
    jn : str
        name of job in directory 'jd'
    i : int
        integer corresponding to index number in parameter file
    overwrite : bool
        overwrite existing files if they are incomplete
    z_int : int (optional)
        correspond to index in 'dict_feb'
    emod_force_val : float or None (optional)
        specify elastic modulus in model file and bypass optimization
    emod_start_val : float or None (optional)
        specify the starting value assigned to elastic modulus optimization.
    emod_min_val : float or None (optional)
        specify the upper bound for elastic modulus optimization search.
    emod_max_val : float or None (optional)
        specify the lower bound for elastic modulus optimization search.
    gamma_force_val : float or None (optional)
        specify relaxation constant in model file and bypass optimization
    gamma_start_val : float or None (optional)
        specify the starting value for relaxation constant assign optimization.
    gamma_min_val : float or None (optional)
        specify the upper bound for relaxation constant optimization search.
    gamma_max_val : float or None (optional)
        specify the lower bound for relaxation constant optimization search.
    tau_force_val : float or None (optional)
        specify time constant in model file and bypass optimization.
    tau_start_val : float or None (optional)
        specify the starting value assign to time constant optimization.
    tau_min_val : float or None (optional)
        specify the upper bound for time constant optimization.
    tau_max_val : float or None (optional)
        specify the lower bound for time constant optimization

    Returns:
    --------
    bool
        'True' if job has been completed successfully; else 'False'.
    """
    ## establish job and model file
    j_pe = Job ("{0}{1}/".format(jd, jn), 'pe')
    j_op = Opt ("{0}{1}/".format(jd, jn), 'opt')
    j_ve = Job ("{0}{1}/".format(jd, jn), 've')
    m_op = ModelFile ("{0}{1}/opt/opt.feb".format(jd, jn))
    m_ve = ModelFile ("{0}{1}/ve/ve.feb".format(jd, jn))

    ## check arguments
    # check job paths
    if not (j_op.has_parameters()):
        print("ERROR :: fitting.update_poroelastic() :: job 'op' does not exist in '{0}{1}'.".format(jd, jn))
        return False
    # check nz_int
    if not (j_pe.has_simulation(i)):
        print("ERROR :: fitting.update_poroelastic() :: simulation integer 'i={0}' does not exist in job '{1}{2}/pe/'.".format(i, jd, jn))
        return False

    ## check the directory
    # establish simulation directory
    dir_op = "{0}{1}/opt/{2}".format(jd, jn, j_op.df_parm.iloc[i-1]['path'])
    n = j_op.df_parm.iloc[i-1]['n']
    jobid = "o{0}".format(n)
    if not (z_int is None): jobid = "z{0}-o{1}".format(z_int, n)
    else: jobid = "{0:s}-o{1}".format(jn, n)
    # if the directory does not eixst
    if not os.path.exists(dir_op):
        # if the  does not, make the directory

        ## ESTABLISH FILES, DATA
        # get the simulation stress-strain data from the poroelastic file
        s_pe = j_pe.get_simulation(i)
        f_d = s_pe.get_displacement_force_lag()
        f_d['f'] = -1 * f_d['f'] # transform force to negative value
        # start optimization file
        o = OptFile()
        o.set_optimization_function(name = obj_fun) # optimization function
        o.set_objective_tolerance(value = obj_tol) # objective tolerance
        o.add_data_list(x_list = f_d['t'].tolist(), y_list = f_d['f'].to_list()) # add optimization data (from poroelastic simulation)
        # generate model file
        m = j_ve.parameterize_model(m = m_op, n = n)
        # get results from optimization job
        df_res = j_op.get_optimization_results()

        ## ESTABLISH VALUES FOR EACH VISCOELASTIC PARAMETER
        ## elastic modulus
        # if a bulk modulus was specified, specify it in the model file
        if emod_force_val is not None:
            # specific the elastic modulus value in the model file
            m.update_element_value(elm_path = emod_xml, value = emod_force_val, format_str = "{0:.4e}")
        else:
            # determine the bounds used for elastic modulus during optimization
            e_l, e_r = get_optimization_bounds(j_op = j_op, i = i, opt_key = emod_key)
            # if either the left or right bounds could not be parsed, use the defaults
            if e_l is None: e_l = emod_min
            if e_r is None: e_r = emod_max
            # for elastic modulus ONLY - there is no time or length scale dependence
            # if enough simulations have been completed, used an average value to set the bounds
            if j_pe.get_sim_num() > 2:
                # if the number of simulations is greater than two, use an average for the elastic modulus
                n_e = 0 # number of elastic modulus values counted
                a_e = 0. # accumulation of elastic modulus values
                for j in range(j_pe.get_sim_num()):
                    n_tmp = j_op.df_parm.iloc[j - 1]['n'] # i -> n
                    v_e = j_op.get_optimized_parameter_value(n = n_tmp, o_key = emod_key) # n -> E_opt
                    if v_e is not None:
                        a_e += v_e
                        n_e += 1
                # if n_e is greater than two, use the second standard deviation to set the bounds
                if n_e > 1:
                    avg = a_e / n_e
                    var = 0.
                    for j in range(j_pe.get_sim_num()):
                        n_tmp = j_op.df_parm.iloc[j - 1]['n'] # i -> n
                        v_e = j_op.get_optimized_parameter_value(n = n_tmp, o_key = emod_key) # n -> E_opt
                        if v_e is not None: var += math.pow(v_e - avg, 2)
                    # the bounds are two standard deviations outside of the average
                    e_l = avg - 2 * math.sqrt(var / (n_e - 1))
                    e_r = avg + 2 * math.sqrt(var / (n_e - 1))
            ## if any bounds were specified in the method call, overwrite the defaults
            # elastic modulus - bounds
            if e_r < e_l:
                # emod right (fast) is smaller than emod left (slow)
                if emod_min_val is None: emod_min_val = e_r
                if emod_max_val is None: emod_max_val = e_l
            else: # e_l < e_r
                # emod left (slow) is smaller than emod right (fast)
                if emod_min_val is None: emod_min_val = e_l
                if emod_max_val is None: emod_max_val = e_r
            # elastic modulus - starting value
            if emod_start_val is None: emod_start_val = (emod_min_val + emod_max_val) / 2.
            if (emod_start_val < emod_min_val) or (emod_start_val > emod_max_val):
                # the starting value is outside of the bounds, inform user
                print("WARNING :: fitting.update_optimization() :: elastic modulus optimization starting value ({0:.4e}) for simulation '{1:s}' is outside of the set bounds ('{2:.4e}', '{3:.4e}').".format(emod_start_val, "{0}{1}/".format(jd, jn), emod_min_val, emod_max_val))
            ## apply bounds to optimization file
            o.add_parameters(min_val = emod_min_val, max_val = emod_max_val, start_val = emod_start_val, name = emod_name, scale = emod_min_val)

        ## relaxation constant
        # if a realxation consemod_nametant was specified, specify it in the model file
        if gamma_force_val is not None:
            m.update_element_value(elm_path = gamma_xml, value = gamma_force_val, format_str = "{0:.4e}")
        else:
            # determing the bounds from previous simulations
            g_l, g_r = get_optimization_bounds(j_op = j_op, i = i, opt_key = gamma_key)
            # if either the left or right bounds could not be parse, used the defaults
            if g_l is None: g_l = gamma_max
            if g_r is None: g_r = gamma_min
            ## set min and max values if not specified in method call
            # relaxation constant (gamma) - bounds
            if g_r < g_l:
                # gamma right (slow) is smaller than gamma left (fast)
                if gamma_min_val is None: gamma_min_val = g_r
                if gamma_max_val is None: gamma_max_val = g_l
            else: # g_l < g_r
                # gamma left (fast) is smaller than gamma right (slow)
                if gamma_min_val is None: gamma_min_val = g_l
                if gamma_max_val is None: gamma_max_val = g_r
            # relaxation constant (gamma) - starting value
            if gamma_start_val is None: gamma_start_val = (gamma_min_val + gamma_max_val) / 2.
            if (gamma_start_val < gamma_min_val) or (gamma_start_val > gamma_max_val):
                # the starting value is outside of the bounds, inform user
                print("WARNING :: fitting.update_optimization() :: relaxation constant optimization starting value ({0:.4e}) for simulation '{1:s}' is outside the set bounds ({2:.4e}, {3:.4e}).".format(gamma_start_val, "{0}{1}/".format(jd, jn), gamma_min_val, gamma_max_val))
            ## apply bounds to optimization file
            o.add_parameters(min_val = gamma_min_val, max_val = gamma_max_val, start_val = gamma_start_val, name = gamma_name, scale = gamma_min_val)

        ## time constant
        # if a time constant was specified, specify it in the model file
        if tau_force_val is not None:
            m.update_element_value(elm_path = tau_xml, value = tau_force_val, format_str = "{0:.4e}")
        else:
            # determine bounds from previous simulations
            t_l, t_r = get_optimization_bounds(j_op = j_op, i = i, opt_key = tau_key)
            # if either of the left or right bounds could not be parsed, use the defaults
            if t_l is None: t_l = tau_max
            if t_r is None: t_r = tau_min
            ## set min and max values if not specified in method call
            # time constant (tau) - bounds
            if t_r < t_l:
                # tau right (slow) is smaller than tau left (fast)
                if tau_min_val is None: tau_min_val = t_r
                if tau_max_val is None: tau_max_val = t_l
            else: # t_l < t_r
                # tau left (fast) is smaller than tau right (slow)
                if tau_min_val is None: tau_min_val = t_l
                if tau_max_val is None: tau_max_val = t_r
            # time constant (tau) - starting value
            if tau_start_val is None: tau_start_val = (tau_min_val + tau_max_val) / 2.
            if (tau_start_val < tau_min_val) or (tau_start_val > tau_max_val):
                # the starting value is outside of the bounds, inform user
                print("WARNING :: fitting.update_optimization() :: time constant optimization starting value ({0:.4e}) for simulation '{1:s}' is outside of the set bounds ({2:.4e}, {3:.4e}).".format(tau_start_val, "{0}{1}/".format(jd, jn), tau_min_val, tau_max_val))
            ## apply bounds to optimization file
            o.add_parameters(min_val = tau_min_val, max_val = tau_max_val, start_val = tau_start_val, name = tau_name, scale = tau_min_val)

        ## SAVE FILES
        os.makedirs(dir_op) # directory does not exist by definition
        o.save_optimization_file(filepath = "{0}{1}.opt".format(dir_op, jobid)) # write the optimization file to the simulation directory
        m.save_model(saveto = dir_op, saveas = "{0}.feb".format(jobid), overwrite = overwrite)
        # write slurm file
        gen_slurm_script (filepath = "{0}{1}.slurm.sub".format(dir_op, jobid),
            jobid = jobid,
            feb_file = "{0}{1}.feb".format(dir_op, jobid),
            opt_file =  "{0}{1}.opt".format(dir_op, jobid),
            time_limit = "2-00:00:00", # two day time limit
            del_feb = True)
        # the optimization job has not completed yet
        return False
    else:
        # the job directory does exist, check if optimization is finished
        # update results
        j_op.get_optimization_results(save = True, overwrite = True)
        # attempt to generate optimized model
        m_o = j_op.generate_optimized_model (m = m_ve, n = i)
        # if the method returns None type, optimization is not done
        if m_o is None: return False
        # from here, the optimizatoin results can be parse from the job.

    return True

def get_optimization_bounds (j_op, i, opt_key):
    """ get bounds for optimization job 'i' from completed optimization jobs.

    helped method for 'update_optimization'. if boundaries cannot be parsed,
    'None' values are returned.

    Arguments:
    ----------
    j_op : Optimization
        optimization job set
    i : int
        corresonds to specific job in 'j_op' which boundaries should be generated for.
    opt_key : str
        corresonds to column key / parameter value in 'j_op' results data frame.

    Returns:
    --------
    int
        left (fast) boundary value
    int
        right (slow) boundary value
    """
    ## CHECK ARGUMENTS
    # check the the results data frame exist
    df_res = j_op.get_optimization_results()
    if df_res is None: return None, None
    # results data frame should have at least three row
    if j_op.get_sim_num() < 3: return None, None
    # 'opt_key' must exist in the results data frame
    if opt_key not in df_res.columns: return None, None
    ## PARSE BOUNDARIES
    # get left value
    j = 0
    l_val = None # initialize the left value
    while l_val is None: # until l_val is not None
        j += 1 # increment j
        i_l = i - j # decrement the left integer
        # if decimentation is beyond simulation number, exit
        if i_l < 1: break # exit loop
        # attempt to parse optimized value
        else: l_val = j_op.get_optimized_parameter_value(n = j_op.df_parm.iloc[i_l - 1]['n'], o_key = opt_key)
    # get the right value
    j = 0
    r_val = None # initialize the left value
    while r_val is None: # until r_val is not None
        j += 1 # increment j
        i_r = i + j # increment the right integer
        # if incrementation is beyond the simulation number
        if i_r > j_op.get_sim_num(): break # exit loop
        # attempt to parse the optimized value
        else: r_val = j_op.get_optimized_parameter_value(n = j_op.df_parm.iloc[i_r - 1]['n'], o_key = opt_key)
    return l_val, r_val

# update viscoelastic jobs in fit job
def update_viscoelastic (jd = None, jn = None, n = None, overwrite = True, z_int = None):
    """ update the specific viscoelastic job.

    Parameters:
    -----------
    jd : str
        path to directory with contains the job
    jn : str
        name of job in directory 'jd'
    n : int
        integer corresponding to 'n' column in parameter file
    overwrite : bool
        overwrite existing files if they are incomplete
    z_int : int (optional)
        correspond to index in 'dict_feb'

    Returns:
    --------
    bool
        'True' if job has been completed successfully; else 'False'.
    """
    ## establish job and model file
    j_ve = Job ("{0}{1}/".format(jd, jn), 've')
    j_op = Opt ("{0}{1}/".format(jd, jn), 'opt')
    m_ve = ModelFile ("{0}{1}/ve/ve.feb".format(jd, jn))

    ## check arguments
    # check job paths
    if not (j_ve.has_parameters()):
        print("ERROR :: fitting.update_viscoelastic() :: job 've' does not exist in '{0}{1}'.".format(jd, jn))
        return False
    # check n
    if not (j_ve.has_simulation(i)):
        print("ERROR :: fitting.update_viscoelastic() :: simulation integer 'i={0}' does not exist in job '{1}{2}/ve/'.".format(i, jd, jn))
        return False

    ## check the directory
    # establish simulation directory
    dir_ve = "{0}{1}/ve/{2}".format(jd, jn, j_ve.df_parm.iloc[i-1]['path'])
    n = j_ve.df_parm.iloc[i-1]['n']
    jobid = "v{0}".format(n)
    if not (z_int is None): jobid = "z{0}-v{1}".format(z_int, n)
    # if the directory does not eixst
    if not os.path.exists (dir_ve):
        ## generate simulation
        # create the directory
        os.makedirs(dir_ve)

        ## generate the model file with optimized parameters
        m_o = j_op.generate_optimized_model(m = m_ve, n = i)
        m_o.save_model(saveto = dir_ve, saveas = "{0}.feb".format(jobid), overwrite = overwrite)

        ## generate the slurm file
        gen_slurm_script (filepath = "{0}{1}.slurm.sub".format(dir_ve, jobid),
            jobid = jobid,
            feb_file = "{0}{1}.feb".format(j_ve.get_simulation(i).get_simulation_path(), jobid),
            time_limit = "15:00", # fifteen minute time limit
            del_feb = True,
            del_xplt = True)
        return False # continue to next int
    else: # if the simulation directory exists
        ## has the simulation completed?
        if not os.path.exists(dir_ve + "febio4.job.out"): return False
        elif not os.path.exists(dir_ve + "febio4.out.csv"):
            # in this case, the outfile exists but the csv file does not
            # attempt to parse the results from the logfile
            success = j_ve.get_simulation(i).parse_logfile()
            if not success: return False # simulation not completed yet
            # past here, results were written and ready for analysis or further use

    return True

# figure showing poroelastic properties
def fig_poro_res (jd, prop, ld = None, norm = False, show = False, save = False, saveto = None):
    """ parse and display optimization results from set of fitting experiments.

    Arguments:
    ----------
    jd : list[str]
        list of directory pathways that lead to fitting experiments
    prop : str
        determines the property that is displayed, must exist in 'prop_list'
    ld : list[str]
        list of labels to use in figure legend, corresponds to each path in 'jd'
    norm : bool
        display results normalized by relevant model parameters
    show : bool
        determines if figure is displayed
    save : bool
        determines if figure and data files are saved
    saveto : str
        path to save results to (default is current working directory, './')

    Returns:
    --------
    Figure
        contains data and figure formatting instructions
    """
    ## check method arguments
    # check list of job directories
    if not isinstance(jd, list) and not isinstance(jd, str):
        # wrong type
        pass
    elif isinstance(jd, str):
        # format string as list
        jd = [jd]
    # loop through each item in the list, check that the paths exists
    for i in range(len(jd) - 1, -1, -1): # transverse list in reverse order
        # check that each item in the list is a string and is a path to a valid directory
        ## TODO removing from jd must also correspond to ld
        if not isinstance(jd[i], str):
            # not string - remove item from list
            raise Exception("ERROR :: fitting.fig_poro_res() :: item in list 'jd' ({0}) must be string type.".format(jd.pop(i)))
        elif not os.path.exists(jd[i]):
            # directory does not exist -remove item from list
            raise Exception("ERROR :: fitting.fig_poro_res() :: path in list 'jd' ({0}) does not exist.".format(jd.pop(i)))
        elif not os.path.exists(jd[i] + '/pe'):
            # directory does not contain poroelastic simulations - remove from list
            raise Exception("ERROR :: fitting.fig_poro_res() :: path in list 'jd' ({0}) does not contain simulation directory 'pe'.".format(jd.pop(i)))

    # check the property
    if prop not in prop_list:
        # unable to identify property
        raise Exception("ERROR :: fitting.fig_poro_res() :: method argument 'prop' ({0}) does not exist in 'prop_list'.".format(prop))

    ## get data
    # loop through each directory
    fig = Figure()
    for i in range(len(jd)):

        # for each length scale
        s = Sweep(jd[i], "pe") # poroelastic sweep at length scale l
        n_cy = s.get_simulation(1).get_number_oscillation_cycles() - 2 # get number of cycles

        # get property
        if prop == hys_key or prop == pow_key:
            df_res = s.get_hysteresis_work() # get energy dissipation
        elif prop == sm_key:
            df_res = s.get_storage_modulus()
        elif prop == lm_key:
            df_res = s.get_loss_modulus()
        elif prop == ps_key:
            df_res = s.get_phase_shift()

        # drop any results that do not make sense
        df_res = df_res.drop(df_res[df_res[n_cy] < 0.].index) # drop negative numbers
        df_res = df_res.dropna(subset = [n_cy]) # drop nan

        # for calculating power, reduce the energy by the oscillation time scale
        if prop == pow_key: df_res[n_cy] = df_res[n_cy] / df_res['T']

        ## get poroelastic parameters, used for normalization
        e_val = s.get_simulation(1).get_key_value('E') # elastic modulus
        k_val = s.get_simulation(1).get_key_value('K') # permiability
        l_val = s.get_simulation(1).get_key_value('L') # length scale - implied

        ## append scale frequency an amplitude to results data frame
        df_res['f_scale'] = [ f * pow(l_val, f_scale_l) * pow(k_val, f_scale_k) * pow(e_val, f_scale_e) for f in df_res['f'].to_list() ]
        df_res['A_scale'] = [ A * pow(l_val, p_scale_l[prop]) * pow(k_val, p_scale_k[prop]) * pow(e_val, p_scale_e[prop]) for A in df_res[n_cy].to_list()]
        if norm:
            fig.append_df(df = df_res, xcol = 'f_scale', ycol = 'A_scale', label = ld[i])
        else:
            print(df_res)
            print(n_cy)
            print(ld)
            fig.append_df(df = df_res, xcol = 'f', ycol = (n_cy ), label = ld[i])

    # format figure, display
    if norm:
        fig.set_axis_label('x', l = freq_ax_label_norm, s = default_axis_label_font_size)
        fig.set_axis_label('y', l = hys_ax_label_norm[prop], s = default_axis_label_font_size)
    else:
        fig.set_axis_label('x', l = freq_ax_label, s = default_axis_label_font_size)
        fig.set_axis_label('y', l = hys_ax_label[prop], s = default_axis_label_font_size)
    fig.set_axis_scale('x', log = True)
    fig.set_axis_scale('y', log = True)
    if save:
        saveas = prop
        if norm: saveas += "-norm"
        if saveto is None: saveto = "./fig/pe/"
        fig.set_saveas(savedir = saveto, filename = saveas)
    fig.set_dpi(default_figure_dpi)

    ## plot results
    f, ax1 = plt.subplots()
    leg = []

    for i in range(len(fig.get_unique_ivals())):
        # get colors
        edge_color = edge_list[i%len(edge_list)]
        mark_color = marker_list[i%len(marker_list)]

        # plot
        label = fig.get_unique_ivals()[i]
        line = ax1.plot(fig.get_xval_list(label), fig.get_yval_list(label), linewidth = default_line_width, marker = fig.get_marker(label), markersize = default_marker_size, c = edge_color, markerfacecolor = mark_color, markeredgecolor = edge_color)
        leg.append(mlines.Line2D([], [], marker = fig.get_marker(label), ls = line[-1].get_ls(), label = fig.get_label(label), color = edge_color, markerfacecolor = mark_color, markeredgecolor = edge_color))

    # add axis labels
    ax1.set_xlabel(fig.get_xaxis_label().get_label(), fontsize = fig.get_xaxis_label().get_size())
    ax1.set_ylabel(fig.get_yaxis_label().get_label(), fontsize = fig.get_yaxis_label().get_size())

    # format axis
    if fig.axis_is_logscale('x'): ax1.set_xscale('log')
    if fig.axis_is_logscale('y'): ax1.set_yscale('log')
    ax1.tick_params(axis = 'both', labelsize = default_tick_font_size)

    # add legend
    plt.legend(handles = leg, fontsize = default_legend_font_size) # , loc = 'upper left'
    if save:
        fig.save_data()
        plt.savefig(fig.get_saveas(), dpi = fig.get_dpi(), bbox_inches='tight')
    if show: plt.show()

    return fig

# show optimization results
def fig_opt_res (jd = None, opt = None, ld = None, norm = False, threshold = None, show = False, save = False, saveto = None):
    """ parse optimization results, display / save them.

    Arguments:
    ----------
    jd : dict[str]
        dictionary that contains list of paths to different 'fit', whose reults
        should be combined into one figures.
    opt : str
        opt_dict key's
    ld : list[str]
        list of labels to use in figure legend, corresponds to each path in 'jd'
    norm : bool
        if 'True' normalizes the timescale according to the default poroelastic model parameters
    save : bool
        save results to local 'fig' directory.
    show : bool
        display results via GUI
    saveto : str
        location to save files to (default is 'fig/')entat

    Returns:
    --------
    Figure
        return formatted figure object
    """
    ## check method arguments
    # check list of job directories
    if not isinstance(jd, list) and not isinstance(jd, str):
        # wrong type
        pass
    elif isinstance(jd, str):
        # format string as list
        jd = [jd]
    # loop through each item in the list, check that the paths exists
    for i in range(len(jd) - 1, -1, -1): # transverse list in reverse order
        # check that each item in the list is a string and is a path to a valid directory
        ## TODO removing from jd must also correspond to ld
        if not isinstance(jd[i], str):
            # not string - remove item from list
            raise Exception("ERROR :: fitting.fig_opt_res() :: item in list 'jd' ({0}) must be string type.".format(jd.pop(i)))
        elif not os.path.exists(jd[i]):
            # directory does not exist -remove item from list
            raise Exception("ERROR :: fitting.fig_opt_res() :: path in list 'jd' ({0}) does not exist.".format(jd.pop(i)))
        elif not os.path.exists(jd[i] + '/opt'):
            # directory does not contain poroelastic simulations - remove from list
            raise Exception("ERROR :: fitting.fig_opt_res() :: path in list 'jd' ({0}) does not contain simulation directory 'opt'.".format(jd.pop(i)))

    # check the property
    if opt not in opt_list:
        # unable to identify property
        raise Exception("ERROR :: fitting.fig_opt_res() :: method argument 'opt' ({0}) does not exist in 'opt_list'.".format(opt))

    ## get data
    # loop through each directory
    fig = Figure()
    for i in range(len(jd)):

        # get the optimization results
        o = Opt(jd[i] + '/', 'opt')
        df_res = o.get_optimization_results(overwrite = True)
        if opt not in list(df_res.columns.values): continue
        # drop any results do not meet the threshold, or are empty
        df_res = df_res[df_res['obj_val'].notna()] # empty
        if threshold is not None: df_res = df_res.drop(df_res[df_res.obj_val > threshold].index) # thrsehold

        # check that the results contain the optimized quantity
        if opt not in list(df_res.columns.values):
            # inform user
            print("ERROR :: fitting.fig_opt_res() :: optimization set '{0}' does not contain specified 'opt' {1}".format(jd[i] + "opt", opt))
            continue

        # if norm, use poroelastic parameters to normalize the time scale
        xcol_key = 'f' # default key for xaxis if normalization is not called for
        if norm:
            # get poroelastic parameters
            j = Job(jd[i], 'pe')
            ## get poroelastic parameters, used for normalization
            e_val = j.get_simulation(1).get_key_value('E') # elastic modulus
            k_val = j.get_simulation(1).get_key_value('K') # permiability
            l_val = j.get_simulation(1).get_key_value('L') # length scale - implied
            df_res['f_norm'] = [f * pow(l_val, f_scale_l) * pow(k_val, f_scale_k) * pow(e_val, f_scale_e) for f in df_res['f'].to_list()]
            df_res[opt + '_norm'] = [n * pow(l_val, o_scale_l[opt]) * pow(k_val, o_scale_k[opt]) * pow(e_val, o_scale_e[opt]) for n in df_res[opt].to_list()]
            xcol_key = 'f_norm'

        ## appen results to figure
        if not norm:
            fig.append_df(df = df_res, xcol = xcol_key, ycol = opt, label = ld[i])
        else:
            fig.append_df(df = df_res, xcol = xcol_key, ycol = opt + '_norm', label = ld[i])

    if len(fig.get_unique_ivals()) == 0 or (len(fig.get_unique_ivals()) == 1 and fig.get_unique_ivals()[0] == ''): return

    # figure formatting
    fig.set_axis_scale('x', log = True)
    fig.set_axis_scale('y', log = True)

    # determine x and y axis labels
    xax_label = freq_ax_label
    if norm: xax_label = freq_ax_label_norm
    # get figure information from opt_fig_yaxis_label
    if (not norm) and (opt in list(opt_fig_yaxis_label.keys())):
        yax_label = opt_fig_yaxis_label[opt]
    elif norm and (opt in list(opt_fig_yaxis_label_norm.keys())):
        yax_label = opt_fig_yaxis_label_norm[opt]
    else:
        yax_label = opt
        if norm: yax_label += "_norm"

    # retrieve the simulation from the poroelastic sweep
    fig.set_axis_label('x', l = xax_label, s = default_axis_label_font_size)
    fig.set_axis_label('y', l = yax_label, s = default_axis_label_font_size)
    if save:
        saveas = opt
        if norm: saveas += "-norm"
        if saveto is None: saveto = "./fig/opt/"
        fig.set_saveas(savedir = saveto, filename = saveas)
        fig.set_dpi(default_figure_dpi)

    ## plotting
    f, ax1 = plt.subplots()
    # ax2 = ax1.twinx()
    leg = []
    # plot data
    l_keys = list(dict_feb.keys())
    for i in range(len(fig.get_unique_ivals())):
        # get colors
        edge_color = edge_list[i%len(edge_list)]
        mark_color = marker_list[i%len(marker_list)]

        # retrive results from figure with
        label = fig.get_unique_ivals()[i]
        line = ax1.plot(fig.get_xval_list(label), fig.get_yval_list(label), linewidth = default_line_width, marker = fig.get_marker(label), markersize = default_marker_size, c = edge_color, markerfacecolor = mark_color, markeredgecolor = edge_color)
        leg.append(mlines.Line2D([], [], marker = fig.get_marker(label), ls = line[-1].get_ls(),  label = label, color = edge_color, markerfacecolor = mark_color, markeredgecolor = edge_color))

    # adjust major and minor ticks for x and y axis
    # add axis labels
    ax1.set_xlabel(fig.get_xaxis_label().get_label(), fontsize = fig.get_xaxis_label().get_size())
    ax1.set_ylabel(fig.get_yaxis_label().get_label(), fontsize = fig.get_yaxis_label().get_size())

    # format axis
    if fig.axis_is_logscale('x'): ax1.set_xscale('log')
    if fig.axis_is_logscale('y'): ax1.set_yscale('log')
    ax1.tick_params(axis = 'both', labelsize = default_tick_font_size)

    # add legend
    plt.legend(handles = leg, fontsize = default_legend_font_size)
    if save:
        fig.save_data()
        plt.savefig(fig.get_saveas(), dpi = fig.get_dpi(), bbox_inches='tight')
    if show:
        plt.show()
    # close figure, return
    plt.close()
    return fig

# figure for lissajou curve
def fig_lj (jd = None, jn = None, n = None, ld = None, norm = False, show = False, save = False, saveto = None):
    """ generate figure showing the lissajou curve for different simulation sets.

    Arguments:
    ----------
    jd : list[str]
        list of directory pathways that lead to specific simulations
    jn : list[str]
    n : list [int]
    ld : list[str]
        list of labels to use in figure legend, corresponds to each path in 'sd'
    norm : bool
        display results normalized by relevant model parameters
    show : bool
        determines if figure is displayed
    save : bool
        determines if figure and data files are saved
    saveto : str
        path to save results to (default is current working directory, './')

    Returns:
    --------
    Figure
        contains data and figure formatting instructions
    """
    ## check method arguments
    # check list of job directories
    if not isinstance(jd, list) and not isinstance(jd, str):
        # wrong type
        pass
    elif isinstance(jd, str):
        # format string as list
        jd = [jd]
    # loop through each item in the list, check that the paths exists
    for i in range(len(jd) - 1, -1, -1): # transverse list in reverse order
        # check that each item in the list is a string and is a path to a valid directory
        ## TODO removing from jd must also correspond to ld
        if not isinstance(jd[i], str):
            # not string - remove item from list
            raise Exception("ERROR :: fitting.fig_poro_res() :: item in list 'jd' ({0}) must be string type.".format(jd.pop(i)))
        elif not os.path.exists(jd[i]):
            # directory does not exist -remove item from list
            raise Exception("ERROR :: fitting.fig_poro_res() :: path in list 'jd' ({0}) does not exist.".format(jd.pop(i)))
        elif not os.path.exists(jd[i] + '/pe'):
            # directory does not contain poroelastic simulations - remove from list
            raise Exception("ERROR :: fitting.fig_poro_res() :: path in list 'jd' ({0}) does not contain simulation directory 'pe'.".format(jd.pop(i)))

    ## get data
    # loop through each directory
    fig = Figure()
    for i in range(len(jd)):

        # for each length scale
        s = Simulation(jd[i], jn[i], n[i])

        ## get poroelastic parameters, used for normalization
        e_val = s.get_key_value('E') # elastic modulus
        k_val = s.get_key_value('K') # permiability
        l_val = s.get_key_value('L') # length scale - implied
        pd.options.mode.chained_assignment = None # need to do this here from some reason ..

        ## get the hysteresis data, append to figure
        d, f = s.show_hysteresis(cycle = s.get_number_oscillation_cycles() - 2, center  = True, show = False, save = False)
        if norm:
            for j in range(len(d)):
                d[j] = d[j] * pow(l_val, lj_d_scale_l) * pow(k_val, lj_d_scale_k) * pow(e_val, lj_d_scale_e)
                f[j] = f[j] * pow(l_val, lj_f_scale_l) * pow(k_val, lj_f_scale_k) * pow(e_val, lj_f_scale_e)
        fig.append_lists(xlist = d, ylist = f, label = ld[i])

    # format figure, display
    if norm:
        fig.set_axis_label('x', l = lj_d_label_norm, s = default_axis_label_font_size)
        fig.set_axis_label('y', l = lj_f_label_norm, s = default_axis_label_font_size)
    else:
        fig.set_axis_label('x', l = lj_d_label, s = default_axis_label_font_size)
        fig.set_axis_label('y', l = lj_f_label, s = default_axis_label_font_size)
    if save:
        saveas = 'lj-{0}'.format(n[0])
        if norm: saveas += "-norm"
        if saveto is None: saveto = "./fig/lj/"
        fig.set_saveas(savedir = saveto, filename = saveas)
    fig.set_dpi(default_figure_dpi)

    ## plot results
    f, ax1 = plt.subplots()
    leg = []
    for i in range(len(fig.get_unique_ivals())):
        # get colors
        edge_color = edge_list[i%len(edge_list)]
        mark_color = marker_list[i%len(marker_list)]

        # plot
        label = fig.get_unique_ivals()[i]
        line = ax1.plot(fig.get_xval_list(label), fig.get_yval_list(label), linewidth = default_line_width, marker = fig.get_marker(label), markersize = default_marker_size, c = edge_color, markerfacecolor = mark_color, markeredgecolor = edge_color)
        leg.append(mlines.Line2D([], [], marker = fig.get_marker(label), ls = line[-1].get_ls(), label = fig.get_label(label), color = edge_color, markerfacecolor = mark_color, markeredgecolor = edge_color))

    # add axis labels
    ax1.set_xlabel(fig.get_xaxis_label().get_label(), fontsize = fig.get_xaxis_label().get_size())
    ax1.set_ylabel(fig.get_yaxis_label().get_label(), fontsize = fig.get_yaxis_label().get_size())

    # add logscale
    if fig.xaxis_is_logscale():
        plt.xscale(fig.get_xaxis_scale(), base = fig.get_xaxis_scale_base())
    if fig.yaxis_is_logscale():
        plt.yscale(fig.get_yaxis_scale(), base = fig.get_yaxis_scale_base())

    # format axis
    if fig.axis_is_logscale('x'): ax1.set_xscale('log')
    if fig.axis_is_logscale('y'): ax1.set_yscale('log')
    ax1.tick_params(axis = 'both', labelsize = default_tick_font_size)

    # add legend
    plt.legend(handles = leg, fontsize = default_legend_font_size) # , loc = 'upper left'
    if save:
        fig.save_data()
        plt.savefig(fig.get_saveas(), dpi = fig.get_dpi(), bbox_inches='tight')
    if show:
        plt.show()
    # close figure
    plt.close()

    return fig

if __name__ == "__main__":

    ## ARGUMENTS
    # first argument: path to directory that contains fitting simulations
    dir_path = sys.argv[1]

    ## SCRIPT
    # loop through each length scale directory
    for l in list(dict_feb.keys()):
        # location of model files for corresponding length scale
        feb_pe = "/home/mpikg/dorsey/Desktop/biphasic/models/bend/scale/" + dict_feb[l] + "/bend_pe.feb"
        feb_ve = "/home/mpikg/dorsey/Desktop/biphasic/models/bend/scale/" + dict_feb[l] + "/bend_ve.feb"

        # does the simulation directory exist for the length scale?
        if not os.path.exists(dir_path + dict_feb[l]):
            # if not make the directory and generate the simulation file structure
            init_fit (jd = dir_path, jn = dict_feb[l], z = float(l), pe_feb = feb_pe, ve_feb = feb_ve)

        # update the directory
        update_fit (jd = dir_path, jn = dict_feb[l])
