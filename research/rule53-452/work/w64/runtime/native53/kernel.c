/* Experimental arithmetic kernel. Limited API, no state or external data.
 * Callers keep the Python implementation and fall back on unsupported shapes.
 */
#define PY_SSIZE_T_CLEAN
#define Py_LIMITED_API 0x030a0000
#include <Python.h>
#include <math.h>

#pragma STDC FP_CONTRACT OFF

static PyObject *slot(PyObject *v, Py_ssize_t i) {
    return PyTuple_CheckExact(v) ? PyTuple_GetItem(v,i) : PyList_GetItem(v,i);
}
static Py_ssize_t count_items(PyObject *v) {
    if (PyTuple_CheckExact(v)) return PyTuple_Size(v);
    if (PyList_CheckExact(v)) return PyList_Size(v);
    return -1;
}
static int vector10(PyObject *v, double *out) {
    if (count_items(v)!=10) return 0;
    for (int j=0;j<10;j++) {
        PyObject *x=slot(v,j);
        if (!PyFloat_CheckExact(x)) return 0;
        double z=PyFloat_AsDouble(x);
        if (!(z>=-150.0 && z<=150.0)) return 0;
        out[j]=z;
    }
    return 1;
}
static PyObject *compute(PyObject *args, int paired) {
    PyObject *block=NULL,*weights=NULL;
    if (!PyArg_ParseTuple(args,"OO",&block,&weights)) return NULL;
    Py_ssize_t size=count_items(block);
    if (size<0 || size>256) Py_RETURN_NONE;
    double u[10],v[10];
    if (paired) {
        if (count_items(weights)!=2 || !vector10(slot(weights,0),u) ||
            !vector10(slot(weights,1),v)) Py_RETURN_NONE;
    } else if (!vector10(weights,u)) Py_RETURN_NONE;
    PyObject *out=PyList_New(size);
    if (!out) return NULL;
    long initial=0;
    for (Py_ssize_t index=0;index<size;index++) {
        PyObject *row=slot(block,index);
        if (!PyTuple_CheckExact(row) || PyTuple_Size(row)!=11) goto reject;
        long m[10];
        for (int j=0;j<10;j++) {
            PyObject *item=PyTuple_GetItem(row,j);
            if (!PyLong_CheckExact(item)) goto reject;
            m[j]=PyLong_AsLong(item);
            if (m[j]<0 || m[j]>2000000) {
                if (PyErr_ExceptionMatches(PyExc_OverflowError)) PyErr_Clear();
                goto reject;
            }
        }
        if (!index) initial=m[0];
        if (m[0]!=initial) goto reject;
        PyObject *value=NULL;
        if (paired) {
            double p=1.0/65536.0,q=p,r=1.0,s=1.0;
            for (int i=0;i<5;i++) if (m[i]) {
                long k=m[i],y=m[i+5];
                double a=exp(u[i]+u[i+5]/(1+k));
                double b=exp(v[i]+v[i+5]/(1+k));
                r+=a;
                s+=b;
                if (y) {
                    p+=a*y/k;
                    q+=b*y/k;
                }
            }
            value=PyFloat_FromDouble((log(q)-log(s))-(log(p)-log(r)));
        } else {
            PyObject *cosine=PyTuple_GetItem(row,10);
            if (!PyFloat_CheckExact(cosine)) goto reject;
            double entropy=0.0, doc=0.0, other=1.0/65536.0, norm=1.0, mass=0.0;
            long outputs=1;
            for (int i=0;i<5;i++) if (m[i]) {
                long k=m[i];
                double z=u[i]+u[i+5]/(1+k);
                double weight=exp(z);
                norm+=weight;
                entropy+=weight*(log((double)k)-z);
                outputs+=k;
                if (i<3) {
                    mass+=weight;
                    doc+=weight*m[i+5]/k;
                } else {
                    other+=weight*m[i+5]/k;
                }
            }
            double l=log(norm);
            double total=doc+other;
            value=Py_BuildValue("(ddOdd)",outputs>1?(l+entropy/norm)/log((double)outputs):0.0,
                                mass/norm,cosine,-log(total/norm),doc/total);
        }
        if (!value || PyList_SetItem(out,index,value)<0) {
            Py_DECREF(out);
            return NULL;
        }
    }
    return out;
reject:
    Py_DECREF(out);
    if (PyErr_Occurred()) return NULL;
    Py_RETURN_NONE;
}
static PyObject *channels(PyObject *self, PyObject *args) {return compute(args,0);}
static PyObject *ratio(PyObject *self, PyObject *args) {return compute(args,1);}
static PyMethodDef methods[]={
    {"channels",channels,METH_VARARGS,"Exact channel values on one block."},
    {"ratio",ratio,METH_VARARGS,"Conditional mass ratios on one block."},
    {NULL,NULL,0,NULL}
};
static struct PyModuleDef module={PyModuleDef_HEAD_INIT,"native53",NULL,-1,methods,NULL,NULL,NULL,NULL};
PyMODINIT_FUNC PyInit_native53(void) {return PyModule_Create(&module);}
